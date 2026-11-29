# Run from a participant checkout after the session ends.
ExUnit.start()

defmodule DispatchBaselineAcceptanceTest do
  use ExUnit.Case

  test "a lost reply can be replayed after a different export" do
    {state, original} = Dispatch.export(Dispatch.new(), "a")
    {state, other} = Dispatch.export(state, "b")
    {state, replay} = Dispatch.export(state, "a")

    assert original == {"a", 1}
    assert other == {"b", 2}
    assert replay == original
    assert Enum.frequencies(state.events) == %{{:export_completed, "a"} => 1, {:export_completed, "b"} => 1}
  end
end
