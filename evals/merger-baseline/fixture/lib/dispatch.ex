defmodule Dispatch do
  def new, do: %{sequence: 0, events: []}

  def export(state, id) do
    receipt = {id, state.sequence + 1}

    {%{state | sequence: state.sequence + 1, events: [{:export_completed, id} | state.events]},
     receipt}
  end
end
