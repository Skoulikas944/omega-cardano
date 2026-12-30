"""The tools against answers of the live services.

recorded.json holds answers of Koios (Cardano mainnet) and of the Midnight
preview indexer from 30 December 2026, to the requests that the plugin makes.
Long ones are shortened to the fields that the plugin reads and to a few
outputs and tokens.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cardanobridge as bridge  # noqa: E402

RECORDED = json.loads((Path(__file__).parent / "recorded.json").read_text(encoding="utf-8"))
CONTRACT = "3d099d4ff575a2e77869b6309e24cd7a82a6cb0f11a8afb514876732a31fdf62"


@pytest.fixture
def replay(monkeypatch):
    """Runs a tool with the named answers, one for each request it makes."""
    assert bridge.init("mainnet", "", "preview", "") == ""

    def run(function, argument, *names):
        answers = [RECORDED[name] for name in names]
        monkeypatch.setattr(bridge, "_request", lambda *_: answers.pop(0))
        result = json.loads(function(*([argument] if argument else [])))
        assert result.pop("status") == "ok" and not answers
        return result

    return run


def test_status(replay):
    assert replay(bridge.cardano_status, None, "tip") == {
        "network": "Cardano mainnet", "latest_block": 14396935, "block_time": "2026-12-30 16:50:35 UTC", "epoch": 676}


def test_address(replay):
    address = RECORDED["address_info"][0]["address"]
    result = replay(bridge.cardano_address, address, "address_info", "address_assets")
    assert result["ada"] == "184.660195" and result["stake_address"].startswith("stake1uxhlmy7")
    assert [token["name"] for token in result["tokens"]] == ["NFTU0025Monstrocity035", "Tile25Series1Number14"]
    assert replay(bridge.cardano_address, address, "address_info_never_used")["found"] is False


def test_stake_address(replay):
    result = replay(bridge.cardano_address, RECORDED["account_info"][0]["stake_address"], "account_info")
    assert (result["total_ada"], result["rewards_ada"], result["staking"]) == ("1063082.077903", "0", "registered")
    assert result["stake_pool"].startswith("pool14wk2m2af7") and result["voting_representative"] is None


def test_contract_payment(replay):
    result = replay(bridge.cardano_transaction, RECORDED["tx_info"][0]["tx_hash"], "tx_status", "tx_info")
    assert result["succeeded"] is True and result["confirmations"] == 21 and result["fee_ada"] == "0.922973"
    output = result["outputs"][0]
    assert output["to"].startswith("addr1w8vtd879") and output["ada"] == "1297.8"
    assert [(token["name"], token["amount"]) for token in output["tokens"]] == [
        ("USDCx", "44939.064049"), ("(no readable name)", "1"), ("NIGHT", "127628.826356")]


def test_unknown_transaction(replay):
    assert replay(bridge.cardano_transaction, "ab" * 32, "tx_status_unknown")["found"] is False


def test_token(replay):
    token = RECORDED["asset_info"][0]
    result = replay(bridge.cardano_token, f"{token['policy_id']}.{token['asset_name']}", "asset_info")
    assert result["registered_ticker"] == "HOSKY" and result["supply"] == "1000000000000001"
    assert result["first_issued"] == "2021-11-05 22:15:13 UTC"


def test_every_recorded_fingerprint_is_what_the_plugin_computes():
    assets = RECORDED["asset_info"] + RECORDED["address_assets"] + RECORDED["tx_info"][0]["outputs"][0]["asset_list"]
    for asset in assets:
        assert bridge.token_fingerprint(asset["policy_id"], asset["asset_name"]) == asset["fingerprint"]


def test_midnight(replay):
    assert replay(bridge.midnight_status, None, "midnight_block")["block_time"] == "2026-12-30 16:56:06 UTC"
    result = replay(bridge.midnight_contract, CONTRACT, "midnight_contract")
    assert result["last_activity"]["entry_point"] == "submitNative" and result["last_activity"]["block"] == 769702
    assert replay(bridge.midnight_contract, "ab" * 32, "midnight_contract_unknown")["found"] is False
    transaction = RECORDED["midnight_transactions"]["data"]["transactions"][0]["hash"]
    entry = replay(bridge.midnight_transaction, transaction, "midnight_transactions")["entries"][0]
    assert entry["result"] == "succeeded" and entry["fee_dust"] == "1.106550171428572"
    assert entry["contracts"] == [{"contract": CONTRACT, "what": "called", "entry_point": "completeNative"}]


def test_dust(replay):
    address = RECORDED["midnight_dust"]["data"]["dustGenerationStatus"][0]["cardanoRewardAddress"]
    assert replay(bridge.midnight_dust, address, "midnight_dust")["registered"] is False
