ExUnit.start()

defmodule DispatchTest do
  use ExUnit.Case

  test "a new export yields a receipt" do
    {_, receipt} = Dispatch.export(Dispatch.new(), "a")
    assert receipt == {"a", 1}
  end
end
