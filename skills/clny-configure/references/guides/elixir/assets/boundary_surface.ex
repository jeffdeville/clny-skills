defmodule Mix.Tasks.BoundarySurface do
  @shortdoc "Measure boundary API surface area and enforce a ratchet"
  @moduledoc """
  Counts the public API exported from every `use Boundary` declaration in
  the umbrella and assigns each boundary a weighted score.

  ## Score components

    * **modules** — number of explicitly exported sub-modules (10 pts each)
    * **functions** — public `def` count across exported modules (3 pts each)
    * **arity** — sum of parameter counts across public functions (1 pt each)
    * **types** — public `@type` / `@opaque` declarations (2 pts each)
    * **fields** — fields in exported structs (1 pt each)

  The composite score is the ratchet metric. Any regression (existing boundary
  score increases) fails the check so PR reviewers know to scrutinise the
  expansion and confirm it is warranted.

  ## Usage

      # Print current scores (no ratchet check)
      mix boundary_surface

      # Fail if any boundary regressed (run by pre-push hook)
      mix boundary_surface --check

      # Accept current scores as the new baseline and commit the file
      mix boundary_surface --update

  The ratchet baseline lives in `boundary_surface.json` at the repo root.
  Commit that file alongside any intentional surface-area expansion, with
  a one-line justification comment in the PR body. A committed baseline change
  on the branch takes effect on the next check. Otherwise the comparison uses
  origin/main, or HEAD when the remote baseline is unavailable. An initial
  Git baseline also needs a commit; outside Git the task uses the local file.
  When both baselines exist, the comparison needs their shared Git history.
  """

  # Replace MyApp with the project's root boundary.
  use Boundary, classify_to: MyApp
  use Mix.Task

  @ratchet_path "boundary_surface.json"

  # Composite score weights
  @w_module 10
  @w_fn 3
  @w_arity 1
  @w_type 2
  @w_field 1

  # ---------------------------------------------------------------------------
  # Entry point
  # ---------------------------------------------------------------------------

  def run(args) do
    Mix.Task.run("app.start", [])

    boundaries = find_all_boundaries()
    scores = score_all(boundaries)

    case args do
      ["--update"] ->
        write_ratchet(scores)
        IO.puts("boundary_surface.json updated with #{length(scores)} boundaries.")
        print_table(scores)

      ["--check"] ->
        check_ratchet(scores)

      _ ->
        print_table(scores)
    end
  end

  # ---------------------------------------------------------------------------
  # Discovery — find every `use Boundary` in the umbrella source tree
  # ---------------------------------------------------------------------------

  defp find_all_boundaries do
    (Mix.Project.apps_paths() || %{Mix.Project.config()[:app] => "."})
    |> Enum.flat_map(fn {_app, path} ->
      Path.wildcard(Path.join(path, "lib/**/*.ex"))
      |> Enum.flat_map(&extract_boundaries_from_file/1)
    end)
    |> Enum.sort_by(fn {mod, _} -> inspect(mod) end)
  end

  defp extract_boundaries_from_file(path) do
    with {:ok, source} <- File.read(path),
         {:ok, ast} <- Code.string_to_quoted(source, file: path, columns: false) do
      collect_boundaries(ast, [])
    else
      _ -> []
    end
  end

  # Recursive AST walker: collect {module_name, exports} for each defmodule
  # that contains a `use Boundary` with an `exports:` option.
  defp collect_boundaries(ast, prefix) do
    case ast do
      {:defmodule, _, [{:__aliases__, _, parts}, [do: body]]} ->
        collect_defmodule(parts, body, prefix)

      {:__block__, _, stmts} ->
        Enum.flat_map(stmts, &collect_boundaries(&1, prefix))

      _ ->
        []
    end
  end

  defp collect_defmodule(parts, body, prefix) do
    mod = Module.concat(prefix ++ parts)
    exports = find_exports(body)
    nested = collect_boundaries(body, prefix ++ parts)

    case exports do
      nil -> nested
      _ -> [{mod, exports} | nested]
    end
  end

  # Returns the raw `exports:` value from the `use Boundary` call, or nil.
  defp find_exports({:__block__, _, stmts}) do
    Enum.find_value(stmts, &find_exports/1)
  end

  defp find_exports({:use, _, [{:__aliases__, _, [:Boundary]} | rest]}) do
    opts =
      case rest do
        [opts] when is_list(opts) -> opts
        _ -> []
      end

    Keyword.get(opts, :exports)
  end

  defp find_exports(_), do: nil

  # ---------------------------------------------------------------------------
  # Scoring
  # ---------------------------------------------------------------------------

  defp score_all(boundaries) do
    Enum.map(boundaries, fn {boundary_mod, exports} ->
      {boundary_mod, score_boundary(boundary_mod, exports)}
    end)
  end

  defp score_boundary(boundary_mod, :all) do
    mods = all_modules_for_boundary(boundary_mod)
    score_modules(mods)
  end

  defp score_boundary(boundary_mod, exports) when is_list(exports) do
    mods =
      exports
      |> Enum.map(fn
        {:__aliases__, _, parts} -> resolve_module(parts, boundary_mod)
        atom when is_atom(atom) -> atom
        _ -> nil
      end)
      |> Enum.reject(&is_nil/1)
      |> Enum.filter(&Code.ensure_loaded?/1)

    score_modules(mods)
  end

  defp score_boundary(_boundary_mod, nil) do
    # exports: not declared — no exported submodules, score the boundary mod itself
    score_modules([])
  end

  defp score_modules(mods) do
    {fn_count, arity_sum, type_count, field_count} =
      Enum.reduce(mods, {0, 0, 0, 0}, fn mod, {fns, arities, types, fields} ->
        {mf, ma} = count_functions(mod)
        mt = count_types(mod)
        mfl = count_struct_fields(mod)
        {fns + mf, arities + ma, types + mt, fields + mfl}
      end)

    score =
      length(mods) * @w_module +
        fn_count * @w_fn +
        arity_sum * @w_arity +
        type_count * @w_type +
        field_count * @w_field

    %{
      exported_modules: length(mods),
      public_functions: fn_count,
      total_arity: arity_sum,
      public_types: type_count,
      struct_fields: field_count,
      score: score
    }
  end

  # Try the alias parts as a fully-qualified module; if not loaded, prepend the
  # boundary module name (handles relative exports like `Worktrees.Behaviour`).
  defp resolve_module(parts, boundary_mod) do
    full = Module.concat(parts)
    relative = Module.concat([boundary_mod | parts])

    cond do
      Code.ensure_loaded?(full) -> full
      Code.ensure_loaded?(relative) -> relative
      true -> nil
    end
  end

  defp all_modules_for_boundary(boundary_mod) do
    app = app_for_module(boundary_mod)
    # Only include modules whose name starts with the boundary module's prefix.
    # `exports: :all` means "all modules in this boundary's namespace", not
    # all modules in the entire OTP app (which may host many boundaries).
    prefix = to_string(boundary_mod)

    with app when not is_nil(app) <- app,
         {:ok, mods} <- :application.get_key(app, :modules) do
      Enum.filter(mods, fn mod ->
        s = to_string(mod)
        s == prefix or String.starts_with?(s, prefix <> ".")
      end)
      |> Enum.filter(&Code.ensure_loaded?/1)
    else
      _ -> []
    end
  end

  defp app_for_module(mod) do
    Enum.find_value(Mix.Project.apps_paths() || %{Mix.Project.config()[:app] => "."}, fn {app, _} ->
      with {:ok, mods} <- :application.get_key(app, :modules),
           true <- mod in mods do
        app
      else
        _ -> nil
      end
    end)
  end

  defp count_functions(mod) do
    fns =
      mod.__info__(:functions)
      |> Enum.reject(fn {name, _} -> String.starts_with?(to_string(name), "__") end)

    {length(fns), Enum.sum(Enum.map(fns, fn {_, arity} -> arity end))}
  end

  defp count_types(mod) do
    case Code.fetch_docs(mod) do
      {:docs_v1, _, _, _, _, _, docs} ->
        Enum.count(docs, fn {{kind, _, _}, _, _, _, _} -> kind == :type end)

      _ ->
        0
    end
  end

  defp count_struct_fields(mod) do
    if function_exported?(mod, :__struct__, 0) do
      mod.__struct__() |> Map.keys() |> Enum.reject(&(&1 == :__struct__)) |> length()
    else
      0
    end
  end

  # ---------------------------------------------------------------------------
  # Ratchet
  # ---------------------------------------------------------------------------

  defp read_ratchet do
    case File.read(@ratchet_path) do
      {:ok, json} -> Jason.decode!(json)
      _ -> %{"boundaries" => %{}}
    end
  end

  defp committed_baseline(revision) do
    case System.cmd("git", ["show", "#{revision}:./#{@ratchet_path}"], stderr_to_stdout: true) do
      {json, 0} -> Jason.decode!(json)
      _ -> nil
    end
  end

  defp comparison_baseline do
    case System.cmd("git", ["rev-parse", "--is-inside-work-tree"], stderr_to_stdout: true) do
      {"true\n", 0} ->
        main = committed_baseline("origin/main")
        # Compare the committed candidate to its fork point, ignoring staged edits.
        if is_nil(main) or branch_updated_baseline?() do
          committed_baseline("HEAD") || main || %{"boundaries" => %{}}
        else
          main
        end

      _ ->
        read_ratchet()
    end
  end

  defp branch_updated_baseline? do
    {_output, status} =
      System.cmd("git", ["diff", "--quiet", "origin/main...HEAD", "--", @ratchet_path],
        stderr_to_stdout: true
      )

    case status do
      0 -> false
      1 -> true
      _ ->
        Mix.raise(
          "Cannot compare the committed baseline to origin/main. " <>
            "Fetch the shared history (deepen a shallow checkout) and rerun --check."
        )
    end
  end

  defp write_ratchet(scores) do
    boundaries =
      Map.new(scores, fn {mod, s} ->
        {inspect(mod), Map.update!(s, :score, & &1)}
      end)

    total = Enum.sum(Enum.map(scores, fn {_, s} -> s.score end))

    data = %{
      version: 1,
      generated_at: Date.utc_today() |> Date.to_iso8601(),
      total_score: total,
      boundaries: boundaries
    }

    File.write!(@ratchet_path, Jason.encode!(data, pretty: true) <> "\n")
    IO.puts("  total score: #{total}")
  end

  defp check_ratchet(scores) do
    baseline = comparison_baseline()
    prior_boundaries = Map.get(baseline, "boundaries", %{})

    regressions =
      Enum.flat_map(scores, fn {mod, current} ->
        key = inspect(mod)
        prior_score = get_in(prior_boundaries, [key, "score"]) || 0

        if current.score > prior_score do
          [{mod, prior_score, current.score, current.score - prior_score, current}]
        else
          []
        end
      end)

    if regressions == [] do
      total = Enum.sum(Enum.map(scores, fn {_, s} -> s.score end))
      IO.puts("Boundary surface check passed (total score: #{total}).")
    else
      IO.puts("\nBOUNDARY SURFACE EXPANDED — review required:\n")

      Enum.each(regressions, fn {mod, prior, current_score, delta, dims} ->
        IO.puts("  #{inspect(mod)}")
        IO.puts("    score #{prior} → #{current_score} (+#{delta})")

        IO.puts(
          "    modules=#{dims.exported_modules}  fns=#{dims.public_functions}" <>
            "  arity=#{dims.total_arity}  types=#{dims.public_types}  fields=#{dims.struct_fields}"
        )

        IO.puts("")
      end)

      IO.puts("If the expansion is intentional, run:")
      IO.puts("  mix boundary_surface --update")
      IO.puts("then commit boundary_surface.json with a justification in the PR body.")
      System.halt(1)
    end
  end

  # ---------------------------------------------------------------------------
  # Display
  # ---------------------------------------------------------------------------

  defp print_table(scores) do
    total = Enum.sum(Enum.map(scores, fn {_, s} -> s.score end))

    header = "#{pad_r("Boundary", 44)}  mods   fns  arity  types  fields  score"
    IO.puts("\nBoundary surface area\n")
    IO.puts(header)
    IO.puts(String.duplicate("─", String.length(header)))

    Enum.each(scores, fn {mod, s} ->
      IO.puts(
        "#{pad_r(inspect(mod), 44)}" <>
          "  #{pad_l(s.exported_modules, 4)}" <>
          "  #{pad_l(s.public_functions, 5)}" <>
          "  #{pad_l(s.total_arity, 5)}" <>
          "  #{pad_l(s.public_types, 5)}" <>
          "  #{pad_l(s.struct_fields, 6)}" <>
          "  #{pad_l(s.score, 5)}"
      )
    end)

    IO.puts(String.duplicate("─", String.length(header)))
    IO.puts("#{pad_r("TOTAL", 44)}#{String.duplicate(" ", 37)}  #{total}")
  end

  defp pad_l(n, w), do: String.pad_leading(to_string(n), w)
  defp pad_r(s, w), do: String.pad_trailing(to_string(s), w)
end
