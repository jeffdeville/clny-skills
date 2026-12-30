defmodule BroodTurn do
  @moduledoc "Run one supervisor-approved Codex subscription turn and return a candidate answer and reported usage."
  alias Brood.Server.{Codex, Credentials}

  def main do
    try do
      :ok = :logger.set_primary_config(:level, :none)
      {:ok, _} = Application.ensure_all_started(:crypto)
      {:ok, _} = Application.ensure_all_started(:telemetry)
      raw = IO.binread(:stdio, :eof)
      true = is_binary(raw) and String.valid?(raw)
      request = Jason.decode!(raw)
      true = is_map(request)
      fields = ~w(nonce instructions prompt model effort codex)
      true = Enum.sort(Map.keys(request)) == Enum.sort(fields)

      Enum.each(fields, fn key ->
        value = Map.fetch!(request, key)
        true = is_binary(value) and String.valid?(value) and String.trim(value) != ""
      end)

      stdout = Process.group_leader()
      {:ok, sink} = StringIO.open("")
      true = Process.group_leader(self(), sink)
      answer = run(request)
      encoded = Jason.encode!(answer)
      :ok = IO.binwrite(stdout, encoded <> "\n")
    rescue
      _ -> System.halt(1)
    catch
      _, _ -> System.halt(1)
    end
  end

  def event(_name, measurements, metadata, {owner, reference}) do
    send(owner, {reference, measurements, metadata})
  end

  defp run(request) do
    %{
      "nonce" => nonce,
      "instructions" => instructions,
      "prompt" => prompt,
      "model" => model,
      "effort" => effort,
      "codex" => exe
    } = request

    true = Path.type(exe) == :absolute and File.regular?(exe)

    {:ok,
     %{
       key: nil,
       source: :codex_subscription,
       tier: "subscription",
       type: :external,
       executable: ^exe
     }} = Credentials.resolve_cli("codex", exe)

    true = effort != "persistent"
    supported = Codex.supported_efforts(model)
    true = is_nil(supported) or (is_list(supported) and effort in supported)
    root = Path.join(System.fetch_env!("BROOD_STATE_DIR"), "turn")
    sandbox = System.fetch_env!("BROOD_PROJECT_ROOT")
    true = Path.type(root) == :absolute
    true = Path.type(sandbox) == :absolute and File.dir?(sandbox)
    # Exclusive creation prevents reuse even after an uncertain earlier call.
    :ok = File.mkdir(root)
    :ok = File.chmod(root, 0o700)

    opts = [
      instructions: instructions,
      tools: [],
      ephemeral: true,
      agent_id: nonce,
      codex_executable: exe,
      root: root,
      sandbox_dir: sandbox,
      model: model,
      effort: effort,
      max_prompt_bytes: 800_000
    ]

    messages = [%{role: "user", text: prompt}]
    true = byte_size(prompt) <= 800_000 and byte_size(instructions) <= 800_000
    rendered = Codex.render_messages(messages, opts)
    true = is_binary(rendered) and String.valid?(rendered)
    true = byte_size(rendered) <= 800_000 and String.ends_with?(rendered, "[user]\n" <> prompt)
    reference = make_ref()

    :ok =
      :telemetry.attach(
        reference,
        [:brood, :provider, :turn],
        &__MODULE__.event/4,
        {self(), reference}
      )

    try do
      {:ok,
       %{
         text: text,
         provider: "codex",
         model: ^model,
         effort: ^effort,
         service_tier: "subscription",
         provider_session: nil,
         output_tokens: result_output
       }} =
        Codex.complete(
          messages,
          nil,
          fn _ -> :ok end,
          fn
            %{event: event} when event in ["reasoning.part", "reasoning.delta"] -> :ok
            _ -> throw(:unexpected_tool)
          end,
          fn -> [] end,
          opts
        )

      true = is_binary(text) and String.valid?(text) and text != ""

      {usage, %{provider: "codex", model: ^model}} =
        receive do
          {^reference, measurements, metadata} -> {measurements, metadata}
        after
          0 -> throw(:missing_usage)
        end

      receive do
        {^reference, _, _} -> throw(:duplicate_usage)
      after
        0 -> :ok
      end

      %{
        duration_ms: duration,
        input_tokens: input,
        cache_read_tokens: cached,
        output_tokens: output
      } = usage

      true = Enum.all?([input, cached, output], &(is_integer(&1) and &1 >= 0))
      true = is_number(duration) and duration >= 0
      true = output == result_output and output > 0 and input + cached > 0

      %{
        nonce: nonce,
        text: text,
        model: model,
        effort: effort,
        input: input,
        cached: cached,
        output: output,
        duration_ms: duration
      }
    after
      :telemetry.detach(reference)
    end
  end
end

BroodTurn.main()
