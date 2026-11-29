defmodule ProjectChecks.NoNestedControlFlow do
  @moduledoc """
  Credo check that detects nested control flow statements.

  Any nesting of `if`, `case`, `cond`, or `with` inside another
  `if`, `case`, `cond`, or `with` reduces readability. This check
  flags all such combinations so developers extract to helper
  functions or use `with` chains instead.
  """

  use Credo.Check,
    base_priority: :low,
    category: :readability,
    explanations: [
      check: """
      Nested control flow statements (`if`, `case`, `cond`, `with`)
      reduce readability regardless of which combination is used.
      Extract inner branches to helper functions or flatten with `with`.

      # Bad — case inside case
      case foo() do
        {:ok, x} ->
          case bar(x) do
            {:ok, y} -> ...
          end
      end

      # Bad — if inside with
      with {:ok, x} <- foo() do
        if some_condition?(x) do
          ...
        end
      end

      # Good — flat with chain
      with {:ok, x} <- foo(),
           {:ok, y} <- bar(x) do
        ...
      end

      # Good — extract to helper
      with {:ok, x} <- foo() do
        handle_result(x)
      end
      """
    ]

  @control_flow_nodes [:case, :cond, :if, :with]

  @doc """
  Walks the AST of `source_file` looking for control flow blocks
  (`if`, `case`, `cond`, `with`) whose clauses contain another
  control flow block. Returns one issue per nested occurrence.
  """
  @impl true
  @spec run(SourceFile.t(), list()) :: list(Credo.Issue.t())
  def run(%SourceFile{} = source_file, params) do
    issue_meta = IssueMeta.for(source_file, params)

    Credo.Code.prewalk(source_file, &traverse(&1, &2, issue_meta))
  end

  # Match any control flow node whose body contains another control flow node
  defp traverse({node_type, meta, args} = ast, issues, issue_meta)
       when node_type in @control_flow_nodes and is_list(args) do
    body = extract_body(node_type, args)

    if nested_control_flow?(body) do
      {ast, [issue_for(issue_meta, meta[:line], node_type) | issues]}
    else
      {ast, issues}
    end
  end

  defp traverse(ast, issues, _issue_meta), do: {ast, issues}

  # Extract the body/clauses from each control flow construct
  defp extract_body(:case, [_expr, [do: clauses]]), do: clauses
  defp extract_body(:cond, [[do: clauses]]), do: clauses
  defp extract_body(:if, [_condition, blocks]), do: blocks
  defp extract_body(:with, args), do: with_body(args)
  defp extract_body(_, _), do: nil

  # `with` puts the do/else block as the last element in args
  defp with_body(args) when is_list(args) do
    case List.last(args) do
      [do: body] -> body
      [do: body, else: else_clauses] -> [body | else_clauses]
      _ -> nil
    end
  end

  # Recursively check if any branch contains a control flow node
  defp nested_control_flow?(nil), do: false

  defp nested_control_flow?({node_type, _, _}) when node_type in @control_flow_nodes, do: true

  defp nested_control_flow?({:->, _, [_pattern, body]}), do: nested_control_flow?(body)

  defp nested_control_flow?({:__block__, _, exprs}) when is_list(exprs), do: Enum.any?(exprs, &nested_control_flow?/1)

  # if/else blocks come as keyword lists [do: ..., else: ...]
  defp nested_control_flow?(blocks) when is_list(blocks) do
    Enum.any?(blocks, fn
      {:do, body} -> nested_control_flow?(body)
      {:else, body} -> nested_control_flow?(body)
      item -> nested_control_flow?(item)
    end)
  end

  defp nested_control_flow?(_), do: false

  defp issue_for(issue_meta, line_no, outer_type) do
    format_issue(issue_meta,
      message: "Nested control flow inside `#{outer_type}` — extract to a helper function or flatten with `with`.",
      line_no: line_no
    )
  end
end
