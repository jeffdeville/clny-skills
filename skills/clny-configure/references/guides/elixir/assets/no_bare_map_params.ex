defmodule ProjectChecks.NoBareMapParams do
  @moduledoc """
  Credo check that flags bare map patterns AND bare `map()` typespecs at public
  function boundaries (parameters AND return types).

  **Remediation is always the same: TYPED STRUCTS WITH CHANGESETS.**

  A bare map at a public function boundary hides the contract. Cross-module
  data must be a typed struct at the consumer — ideally `Ecto.Schema` (embedded
  or persisted) with `changeset/2` validation. Untyped maps do not remove
  coupling; they relocate it from compiler-enforced (where it's free) to
  convention-enforced (where it's paid every time anyone reads the code).

  ## What is flagged

      # Bad — bare map pattern in a public param
      def create(%{name: name, email: email}), do: ...

      # Bad — @spec declares plain map() for a public function parameter
      @spec emit(map(), map()) :: :ok
      def emit(state, payload), do: ...

      # Bad — @spec declares plain map() as a return type
      @spec lookup(id) :: map()
      def lookup(id), do: ...

      # Bad — bare map() nested anywhere in a typespec
      @spec list_all() :: list(map())
      @spec fetch(id) :: {:ok, map()} | {:error, term()}
      def list_all(), do: ...

  ## What is exempt

  - Private functions (`defp`)
  - `@impl` callbacks (all clauses of a function marked `@impl`)
  - Framework callbacks listed in `excluded_function_names`
  - Maps with exclusively string keys in patterns (external JSON/HTTP data)
  - Structural typespecs with concrete keys, e.g. `%{required(:k) => v}` —
    these already declare a contract; only bare `map()` / `map(_, _)` is flagged

  ## Surviving exemptions and why

  Each name in the default `excluded_function_names` list exists for a
  documented architectural reason. New names should not be added casually.

  - **Phoenix LiveView / OTP callbacks** (`handle_event`, `handle_info`,
    `handle_call`, `handle_cast`, `handle_params`, `handle_async`,
    `handle_continue`, `handle_in`) — receive maps by framework convention.
    Ideally every clause carries `@impl` (which already exempts), but in
    practice some don't, and the day's fight is not adding `@impl` to every
    LiveView. Keep the names as a fallback exemption.
  - **HEEx component callbacks** (`icon`, `input`, `button`) — Phoenix
    component conventions accept assigns maps by design and `@impl` does
    not apply to components.
  - **Schema conventions** (`changeset`, `new_changeset`) — every Ecto
    schema's `changeset/2` takes attrs as a map. This IS the architectural
    protocol the rest of the codebase converges on; flagging it would be
    flagging the remediation.

  Generic names like `call`, `init`, `log`, and `execute` were intentionally
  removed: they were too broad and silenced violations on functions that
  happened to share those names. Real callbacks should carry `@impl`, which
  is the precise exemption mechanism.

  ## Remediation

  Define a typed struct for the contract. If the data is validated or
  persisted, use `Ecto.Schema` (embedded or real) with a `changeset/2`:

      defmodule MyApp.Foo.Bar do
        use Ecto.Schema
        import Ecto.Changeset

        @primary_key false
        embedded_schema do
          field :name, :string
          field :email, :string
        end

        def changeset(bar \\\\ %__MODULE__{}, attrs) do
          bar
          |> cast(attrs, [:name, :email])
          |> validate_required([:name, :email])
        end

        def new(attrs) do
          %__MODULE__{}
          |> changeset(attrs)
          |> Ecto.Changeset.apply_action(:parse)
        end
      end

  Then the public function signature becomes:

      @spec create(MyApp.Foo.Bar.t()) :: {:ok, MyApp.Foo.Bar.t()} | {:error, _}
      def create(%MyApp.Foo.Bar{} = bar), do: ...

  If the value is a framework-supplied map you don't control, exempt via
  `@impl` or the `excluded_function_names` config. Do NOT bypass with
  `# credo:disable-for-next-line` — that hides the architectural tell.
  """

  use Credo.Check,
    base_priority: :higher,
    category: :warning,
    param_defaults: [
      excluded_function_names: ~w(
        handle_event handle_info handle_call handle_cast handle_params
        handle_async handle_continue handle_in
        icon input button
        changeset new_changeset
      )a,
      excluded_files: []
    ],
    explanations: [
      check: """
      TYPED STRUCTS WITH CHANGESETS.

      Public functions MUST accept typed structs (ideally Ecto.Schema with
      changeset/2), not bare `%{}` patterns or `@spec map()` typespecs.
      The same rule applies to return typespecs: a function that returns
      `map()` leaks an untyped contract back to its caller.

      Bare maps at module boundaries hide the contract. The remediation is
      always the same: define an Ecto.Schema (embedded is fine for process-
      only data), add a changeset/2, and accept/return the struct in the
      function signature. See the moduledoc for a worked example.
      """,
      params: [
        excluded_function_names: """
        Function names to skip (atoms). Defaults include Phoenix/OTP
        callbacks, HEEx component callbacks, and Ecto schema constructors
        (`changeset`, `new_changeset`) that take maps by architectural
        convention. Generic names (`call`, `init`, `log`, `execute`) are
        intentionally NOT exempt — real callbacks should carry `@impl`.
        """,
        excluded_files: """
        Files to skip (glob strings, project-relative). Intended for the
        remediation-debt grandfather list: pre-existing files with bare-map
        violations that will be fixed incrementally. New files MUST NOT be
        added here — each removal shrinks debt.
        """
      ]
    ]

  alias Credo.SourceFile

  @impl true
  @spec run(SourceFile.t(), list()) :: list(Credo.Issue.t())
  def run(%SourceFile{} = source_file, params) do
    if file_excluded?(source_file, params) do
      []
    else
      issue_meta = IssueMeta.for(source_file, params)
      excluded = params |> Params.get(:excluded_function_names, __MODULE__) |> MapSet.new()

      # Pass 1: collect function names marked @impl anywhere in the module.
      impl_fns = find_impl_function_names(source_file)
      skip_fns = MapSet.union(impl_fns, excluded)

      # Pass 2: collect function names whose @spec declares bare map() in a
      # parameter OR in the return type, at any nesting depth.
      spec_violations = find_bare_map_specs(source_file, skip_fns)

      # Pass 3: flag (a) bare-map literal patterns in non-skipped public defs
      # AND (b) defs whose @spec has bare map() per Pass 2.
      Credo.Code.prewalk(
        source_file,
        &traverse(&1, &2, issue_meta, skip_fns, spec_violations)
      )
    end
  end

  # Grandfather-list check: is this file in the excluded_files debt list?
  # Credo may give us an absolute OR relative filename depending on how it
  # was invoked, so match via `String.ends_with?` on the project-relative
  # suffix. This keeps the config list authored as project-relative paths.
  defp file_excluded?(%SourceFile{filename: path}, params) do
    case Params.get(params, :excluded_files, __MODULE__) do
      [] ->
        false

      patterns when is_list(patterns) ->
        Enum.any?(patterns, fn pat -> String.ends_with?(path, pat) end)
    end
  end

  # Pass 1: collect function names preceded by @impl anywhere in the module.
  defp find_impl_function_names(source_file) do
    {_names, acc} =
      Credo.Code.prewalk(source_file, &collect_impl_fns/2, {false, MapSet.new()})

    acc
  end

  defp collect_impl_fns({:@, _, [{:impl, _, [value]}]} = ast, {_pending, names})
       when value != false and value != nil do
    {ast, {true, names}}
  end

  defp collect_impl_fns({:def, _, args} = ast, {true, names}) when is_list(args) do
    name = extract_fn_name(args)
    {ast, {false, MapSet.put(names, name)}}
  end

  defp collect_impl_fns({:def, _, _} = ast, {_pending, names}) do
    {ast, {false, names}}
  end

  defp collect_impl_fns(ast, acc), do: {ast, acc}

  # Pass 2: find @spec nodes whose params or return type contain bare map().
  # Returns a map of %{function_name => {line, kind}} for flagging,
  # where `kind` is :param or :return — used only to shape the message.
  defp find_bare_map_specs(source_file, skip_fns) do
    {_acc, violations} =
      Credo.Code.prewalk(source_file, &collect_bare_map_specs(&1, &2, skip_fns), {nil, %{}})

    violations
  end

  defp collect_bare_map_specs(
         {:@, _meta, [{:spec, _, [{:"::", _, [{name, call_meta, params}, return]}]}]} = ast,
         {_, violations},
         skip_fns
       )
       when is_atom(name) and is_list(params) do
    skipped? = MapSet.member?(skip_fns, name)

    cond do
      skipped? ->
        {ast, {nil, violations}}

      Enum.any?(params, &contains_bare_map?/1) ->
        {ast, {nil, Map.put(violations, name, {call_meta[:line], :param})}}

      contains_bare_map?(return) ->
        {ast, {nil, Map.put(violations, name, {call_meta[:line], :return})}}

      true ->
        {ast, {nil, violations}}
    end
  end

  defp collect_bare_map_specs(ast, acc, _skip_fns), do: {ast, acc}

  # Walk a typespec AST recursively; return true if any node is a bare `map()`
  # or `map(_, _)`. Crucially, this is NOT triggered by:
  #   - `keyword()`, `Keyword.t()`, `[{atom, term}]` — not the `:map` AST node.
  #   - `%MyStruct{}` — `{:%, _, [...]}` AST, walked into but never matches `:map`.
  #   - `%{required(:k) => v}` with concrete keyed pairs — `{:%{}, _, pairs}`,
  #     walked into but never matches the bare `:map` zero-arity / two-arity form.
  defp contains_bare_map?(ast) do
    {_ast, hit?} =
      Macro.prewalk(ast, false, fn
        node, true ->
          {node, true}

        {:map, _, []} = node, _ ->
          {node, true}

        {:map, _, nil} = node, _ ->
          {node, true}

        {:map, _, [_, _]} = node, _ ->
          {node, true}

        node, false ->
          {node, false}
      end)

    hit?
  end

  # Pass 3: flag public defs with bare-map patterns OR whose @spec had a bare map().
  defp traverse({:def, meta, args} = ast, issues, issue_meta, skip_fns, spec_violations)
       when is_list(args) do
    name = extract_fn_name(args)
    skipped? = MapSet.member?(skip_fns, name)

    cond do
      skipped? ->
        {ast, issues}

      bare_map_in_params?(args) ->
        issue =
          format_issue(issue_meta,
            message:
              "TYPED STRUCTS WITH CHANGESETS — public function `#{name}/?` accepts a bare map pattern. Define an Ecto.Schema (embedded is fine) with changeset/2 and accept the struct. See ProjectChecks.NoBareMapParams moduledoc for the pattern.",
            line_no: meta[:line],
            priority: 20
          )

        {ast, [issue | issues]}

      Map.has_key?(spec_violations, name) ->
        {spec_line, kind} = Map.fetch!(spec_violations, name)

        position =
          case kind do
            :param -> "a bare `map()` parameter"
            :return -> "a bare `map()` return type"
          end

        issue =
          format_issue(issue_meta,
            message:
              "TYPED STRUCTS WITH CHANGESETS — public function `#{name}/?` has `@spec` declaring #{position}. Define an Ecto.Schema (embedded is fine) with changeset/2 and type the contract as the struct. See ProjectChecks.NoBareMapParams moduledoc for the pattern.",
            line_no: spec_line || meta[:line],
            priority: 20
          )

        {ast, [issue | issues]}

      true ->
        {ast, issues}
    end
  end

  defp traverse(ast, issues, _issue_meta, _skip_fns, _spec_violations), do: {ast, issues}

  # Extract the function name from def args.
  # `def` with a block body has args = [head, [do: body]]; `def` with a do: shortcut
  # has args = [head, [do: body]]; either way we match the head, which may itself
  # be wrapped in a `when` guard.
  defp extract_fn_name([{:when, _, [{name, _, _} | _]} | _]) when is_atom(name), do: name
  defp extract_fn_name([{name, _, _} | _]) when is_atom(name) and name != :when, do: name
  defp extract_fn_name(_), do: nil

  defp bare_map_in_params?([{:when, _, [call | _guards]}]) do
    case call do
      {_name, _, params} when is_list(params) -> Enum.any?(params, &bare_map?/1)
      _ -> false
    end
  end

  defp bare_map_in_params?([{_name, _, params} | _]) when is_list(params) do
    Enum.any?(params, &bare_map?/1)
  end

  defp bare_map_in_params?(_), do: false

  # %{key: value} — bare map literal, but skip maps with only string keys
  # (string-key maps represent external data like HTTP params/JSON, not internal structs)
  defp bare_map?({:%{}, _, pairs}) when is_list(pairs), do: not all_string_keys?(pairs)
  defp bare_map?({:%{}, _, _}), do: true

  # %{} = var or var = %{} — match with bare map on either side
  defp bare_map?({:=, _, [left, right]}), do: bare_map?(left) or bare_map?(right)

  # Everything else (structs, atoms, variables, etc.)
  defp bare_map?(_), do: false

  # Check whether all map keys are string literals.
  # In the AST, `%{"foo" => bar}` produces tuple pairs `{key, val}`,
  # while `%{foo: bar}` produces a keyword list `[foo: bar]`.
  # An empty map has no keys, so it's not "all string keys" (still flagged).
  defp all_string_keys?([]), do: false

  defp all_string_keys?(pairs) do
    Enum.all?(pairs, fn
      {key, _val} when is_binary(key) -> true
      _ -> false
    end)
  end
end
