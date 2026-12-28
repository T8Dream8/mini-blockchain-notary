from src.transaction import Transaction, TxInput, TxOutput


def make_coinbase():
    return Transaction.create_coinbase("alice_address", 100)


def make_tx():
    coinbase = make_coinbase()
    return Transaction(
        [TxInput(coinbase.tx_id, 0)],
        [TxOutput("bob_address", 70), TxOutput("alice_address", 30)],
    )


def test_tx_id_is_64_hex():
    tx = make_coinbase()
    assert len(tx.tx_id) == 64
    int(tx.tx_id, 16)  # 能按十六进制解析就说明全是合法字符


def test_same_tx_same_id():
    assert make_coinbase().tx_id == make_coinbase().tx_id
    assert make_tx().tx_id == make_tx().tx_id


def test_change_output_changes_id():
    coinbase = make_coinbase()
    a = Transaction([TxInput(coinbase.tx_id, 0)], [TxOutput("bob_address", 70)])
    b = Transaction([TxInput(coinbase.tx_id, 0)], [TxOutput("bob_address", 71)])
    assert a.tx_id != b.tx_id


def test_change_input_changes_id():
    coinbase = make_coinbase()
    a = Transaction([TxInput(coinbase.tx_id, 0)], [TxOutput("bob_address", 70)])
    b = Transaction([TxInput(coinbase.tx_id, 1)], [TxOutput("bob_address", 70)])
    assert a.tx_id != b.tx_id


def test_coinbase_flag():
    assert make_coinbase().is_coinbase() is True
    assert make_tx().is_coinbase() is False


def test_signature_does_not_change_tx_id():
    tx = make_tx()
    old_id = tx.tx_id
    tx.inputs[0].signature = "签名占位"
    assert tx.tx_id == old_id


def test_to_dict_and_from_dict():
    tx = make_tx()
    d = tx.to_dict()
    restored = Transaction.from_dict(d)
    assert restored.tx_id == tx.tx_id
    assert restored.outputs[1].amount == 30


def test_from_dict_detects_tamper():
    tx = make_tx()
    d = tx.to_dict()
    d["outputs"][0]["amount"] = 999
    try:
        Transaction.from_dict(d)
        assert False, "篡改应该被检测到"
    except ValueError:
        pass


def test_amount_must_be_positive():
    try:
        TxOutput("bob_address", 0)
        assert False, "金额为 0 应该报错"
    except ValueError:
        pass
