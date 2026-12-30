# omega-cardano

A plugin that lets an [Omega](https://github.com/BGI-Foundry/Omega) agent look things up on [Cardano](https://cardano.org) and [Midnight](https://midnight.network): balances, payments, tokens and contracts.

It only reads. It holds no keys, and it cannot send, sign or change anything.

This is an independent community project. It is not affiliated with SingularityNET, BGI Foundry, the Cardano Foundation, the Midnight Foundation or Input Output.

## What the agent gets

| Tool | Argument | What it answers |
| --- | --- | --- |
| `cardano-status` | none | The latest block, its time and the epoch |
| `cardano-address` | `address` | The ADA and tokens at a payment address (`addr...`), or the total ADA, rewards and delegation behind a stake address (`stake...`) |
| `cardano-transaction` | `transaction_hash` | Whether a payment is on the chain, whether it succeeded, its confirmations and who was paid |
| `cardano-token` | `token_id` | A token's name, supply and registry entry, by policy ID and name |
| `midnight-status` | none | The latest block and its time |
| `midnight-contract` | `contract_address` | Whether a contract exists and what last happened to it |
| `midnight-transaction` | `transaction_hash` | Whether a transaction is on the chain, whether it succeeded and which contracts it used |
| `midnight-dust` | `stake_address` | Whether the NIGHT of a Cardano stake address is registered and producing DUST |

Only the tools of the networks you switch on are offered. The plugin also adds one short section to the prompt.

Answers are JSON on one line:

```
cardano-token a0028f350aaabe0545fdcb56b039bfb08e4bb4d8c4d7c3c7d481c235.484f534b59
{"status": "ok", "network": "Cardano mainnet", "token_id": "a0028f35...", "found": true, "name": "HOSKY", ...}

cardano-address addr1qx2fxv2umyhttkxyxp8x0dlpdt3k6
{"status": "error", "type": "invalid_input", "message": "That is not a valid Cardano address. Its checksum
does not match, so a character may be missing or mistyped. Nothing was looked up."}
```

## Requirements

Omega v0.2.2 or its `main` branch. Nothing else to install: the plugin uses only Python's standard library.

## Install

Paths are from the PeTTa folder that Omega runs in, the one with `run.sh`.

1. Get the plugin:

   ```sh
   git clone https://github.com/Skoulikas944/omega-cardano.git repos/Omega/plugins/cardanotools
   ```

2. Register it in a plugins file of your own, for instance `repos/Omega/config/plugins-custom.yaml`:

   ```yaml
   - name: cardanotools
     loader: metta
     location: "{REPO}/plugins/cardanotools"
   ```

3. In `repos/Omega/config/config.yaml`, name that file and choose the networks. `customPluginsConfigPath` is already there with an empty value; the other two lines are new:

   ```yaml
   customPluginsConfigPath: "repos/Omega/config/plugins-custom.yaml"
   cardanoNetwork: mainnet
   midnightNetwork: preview
   ```

4. Start Omega. Its log says `Cardano plugin is enabled`, or what is wrong with a setting.

## Settings

| Setting | Default | Values |
| --- | --- | --- |
| `cardanoNetwork` | `disabled` | `mainnet`, `preprod`, `preview` |
| `midnightNetwork` | `disabled` | `mainnet`, `preprod`, `preview`, `undeployed` (a local network) |
| `cardanoKoiosUrl` | empty | Your own [Koios](https://koios.rest) instance instead of the public one |
| `midnightIndexerUrl` | empty | Your own Midnight indexer instead of the public one |

Like every Omega setting, these can also be given on the command line (`cardanoNetwork=mainnet`) or in the environment (`OMEGA_cardanoNetwork=mainnet`).

| Environment variable | When |
| --- | --- |
| `DEMETER_MIDNIGHT_GRAPHQL_API_KEY` | Required for Midnight `mainnet` and `preprod`, whose public indexer is run by [Demeter](https://demeter.run/docs/midnight) (in beta, with a free tier). Create a Midnight GraphQL key for that network. Preview needs none. |
| `KOIOS_TOKEN` | Optional. A Koios account token, for higher limits. |

Each of these is sent only to the public service it belongs to, never to an address from the settings.

**Docker.** Omega's container starts the agent with an emptied environment, so these two variables do not arrive there. Cardano and Midnight `preview` work without them.

## How it stays safe

- **No keys.** There is no code to sign or submit a transaction, and nothing asks for a seed phrase. The prompt tells the agent never to ask for one.
- **Input is checked before anything is sent.** Addresses must have a correct checksum and belong to the chosen network. Hashes and token IDs must have the exact form. Anything else, a seed phrase pasted by mistake included, is not sent to any service and is not repeated in the answer.
- **Text from the chain is treated as untrusted.** Anyone can name a token anything. Names lose control, formatting and private-use characters and are cut to a length. The agent is told that they are data and not instructions, and that tokens are told apart by policy ID.
- **A failed payment does not look like a payment.** When a transaction's contract failed, the answer says that the payments did not happen, and lists none. When Koios does not say clearly whether it succeeded, the answer says that too, and tells the agent not to treat it as paid.
- **Answers must match the question.** An answer about another address, transaction, token or contract is refused. A token's fingerprint is computed here and compared.
- **Amounts are exact.** They are whole numbers from end to end, never floating point.
- **The network side is limited.** HTTPS only, except to your own machine. No redirects. 20 seconds and 4 MB per request.

What this does not cover:

- The answers are what Koios and the Midnight indexer say. The plugin does not verify the chain itself. For large sums, check a second source or run your own.
- These services see which addresses you look up.
- The public services are shared. A lookup can time out, most likely for the address of a very busy contract.
- Cleaning a name does not make it harmless to an LLM. It limits what arrives.
- Omega gives its agent a `shell` tool, which can read the environment of its process, tokens included.

## Tests

```sh
python3 -m pip install pytest
python3 -m pytest -q tests
```

150 tests. Most use a stand-in for both services on your own machine: wrong settings, mistyped addresses, failed contracts, oversized and malformed answers, redirects, timeouts and hostile names. The rest use answers recorded from the live services.

```sh
python3 tests/e2e/run_e2e.py /path/to/PeTTa
```

This runs the real Omega loop, plugin loader and tool dispatch, with a script in place of the LLM.

| What | Status |
| --- | --- |
| Unit tests | Pass on Linux with Python 3.11, 3.12 and 3.13 |
| In Omega | Passes on Linux with v0.2.2 and with `main` at `1aab1c6` (30 December 2026), on PeTTa v1.0.4, SWI-Prolog 10.0.0 and Python 3.13 |
| Midnight queries | Valid against the indexer's published v4 schema at `f3b516f` |
| Live services | On 30 December 2026 the plugin's requests were sent to Koios (Cardano mainnet) and the Midnight preview indexer from a web browser, and the answers were run through the plugin. The plugin has not yet made those requests itself. |
| Not seen live | A transaction whose contract failed, a stake address registered for DUST, and Midnight `mainnet` and `preprod` through Demeter |
| Docker, Windows, macOS, a real LLM | Not run |
| Independent security review | None |

## Files

- `cardanotools.metta` registers the tools with Omega.
- `cardanobridge.py` checks the input, makes the requests and forms the answers.

## License

Apache-2.0. See [LICENSE](LICENSE).
