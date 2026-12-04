# Demonstration

## Inspect two phrasings of the same request

Both commands reach `net.dns-change` and extract the resolver `9.9.9.9`. The answer bucket contains a human-written guide. The trace shows the recognized phrases and the changes to active candidate paths in order.

```sh
cz trace 'Change my computer DNS to 9.9.9.9'
cz trace 'For my computer, can I switch the DNS resolver to 9.9.9.9?'
```

The next three traces illustrate clarification, scope and negation. Each trace runs routing only. A validated action can also be inspected without opening an approval prompt.

```sh
cz trace 'Flush DNS or change its resolver?'
cz trace 'Flush DNS on my smartphone'
cz trace "Don't flush the DNS cache"
cz trace 'Flush my DNS cache'
```

## Inspect an action preview

```sh
cz repl
```

Enter `flush my DNS cache`. Cortex Zero displays the command and asks for next-turn consent. Enter `no` to cancel. The automated safety suite records the authorized flow through the action and verification steps using a recording runner.

## Verify local inference

Follow the Lemonade setup and run the opted-in integration suite. Its live requests exercise real decoding as well as failure handling. A deterministic DNS trace can run with the same model configured. Its `model_invoked` field remains false because the request reaches an admissible path directly.

```sh
cz trace --backend lemonade --model user.CortexZero-Gemma 'Change my computer DNS to 9.9.9.9'
```

[Installation](INSTALL.md) · [Lemonade setup](LEMONADE.md) · [Run evidence](evidence/)
