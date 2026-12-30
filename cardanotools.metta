; Cardano and Midnight lookups for Omega. Read-only.
;
; This file registers the tools with the agent. Everything else, the checks on
; the arguments, the requests and the form of the answers, is in
; cardanobridge.py in this folder. Omega's MeTTa plugin loader puts the folder
; on sys.path before it imports this file, so py-call finds it.
;
; Settings (config/config.yaml, OMEGA_<name> or command line):
;   cardanoNetwork      disabled | mainnet | preprod | preview
;   midnightNetwork     disabled | mainnet | preprod | preview | undeployed
;   cardanoKoiosUrl     your own Koios instance, empty for the public one
;   midnightIndexerUrl  your own Midnight indexer, empty for the public one
;
; Both networks are disabled until the operator chooses one.

(= (cardanoNetwork) (empty))
(= (midnightNetwork) (empty))
(= (cardanoKoiosUrl) (empty))
(= (midnightIndexerUrl) (empty))

(= (loadOmegaPlugin)
    (progn
        (configure cardanoNetwork disabled)
        (configure midnightNetwork disabled)
        (configure cardanoKoiosUrl "")
        (configure midnightIndexerUrl "")
        (if (and (== (cardanoNetwork) disabled) (== (midnightNetwork) disabled))
            (log INFO "cardano-plugin" "Cardano plugin is disabled")
            ; init returns an empty string, or one line that says what is wrong.
            (let $problem (py-call (cardanobridge.init (cardanoNetwork) (cardanoKoiosUrl) (midnightNetwork) (midnightIndexerUrl)))
                (if (> (string_length $problem) 0)
                    (Error
                        (_loadOmegaPlugin)
                        (strings-concat ("Cardano plugin did not start: " $problem)))
                    (progn
                        (if (== (cardanoNetwork) disabled) () (addCardanoTools))
                        (if (== (midnightNetwork) disabled) () (addMidnightTools))
                        (add-prompt-extension cardano_tools (py-call (cardanobridge.prompt_text)))
                        (log INFO "cardano-plugin" "Cardano plugin is enabled")))))))

(= (addCardanoTools)
    (progn
        (add-skill
            cardano-status
            "Get the latest block, its time and the epoch of the Cardano network."
            ())
        (add-skill
            cardano-address
            "Look up the ADA and tokens at a Cardano payment address (addr...), or the total ADA, rewards and delegation of a wallet by its stake address (stake...)."
            (address))
        (add-skill
            cardano-transaction
            "Check whether a Cardano transaction is on the chain, whether it succeeded, how many confirmations it has and who was paid."
            (transaction_hash))
        (add-skill
            cardano-token
            "Look up a Cardano token by its ID: policy ID, a dot, then the token name in hex."
            (token_id))))

(= (addMidnightTools)
    (progn
        (add-skill
            midnight-status
            "Get the latest block of the Midnight network and its time."
            ())
        (add-skill
            midnight-contract
            "Check whether a contract exists on Midnight and what last happened to it."
            (contract_address))
        (add-skill
            midnight-transaction
            "Check whether a Midnight transaction is on the chain, whether it succeeded and which contracts it used."
            (transaction_hash))
        (add-skill
            midnight-dust
            "Check whether the NIGHT held by a Cardano stake address (stake...) is registered and producing DUST on Midnight."
            (stake_address))))

(= (cardano-status)
    (py-call (cardanobridge.cardano_status)))

(= (cardano-address $address)
    (py-call (cardanobridge.cardano_address $address)))

(= (cardano-transaction $transaction_hash)
    (py-call (cardanobridge.cardano_transaction $transaction_hash)))

(= (cardano-token $token_id)
    (py-call (cardanobridge.cardano_token $token_id)))

(= (midnight-status)
    (py-call (cardanobridge.midnight_status)))

(= (midnight-contract $contract_address)
    (py-call (cardanobridge.midnight_contract $contract_address)))

(= (midnight-transaction $transaction_hash)
    (py-call (cardanobridge.midnight_transaction $transaction_hash)))

(= (midnight-dust $stake_address)
    (py-call (cardanobridge.midnight_dust $stake_address)))
