from src.block import Block, create_genesis_block, validate_chain
from src.transaction import Transaction, TxInput, TxOutput


def test_block_with_transactions_validates():
    chain = [create_genesis_block()]
    coinbase = Transaction.create_coinbase("alice_address", 100)
    tx = Transaction(
        [TxInput(coinbase.tx_id, 0)],
        [TxOutput("bob_address", 70), TxOutput("alice_address", 30)],
    )
    chain.append(Block(1, [coinbase, tx], chain[-1].hash, timestamp=1000.0))
    ok, msg = validate_chain(chain)
    assert ok, msg


def test_tamper_transaction_in_block_detected():
    chain = [create_genesis_block()]
    coinbase = Transaction.create_coinbase("alice_address", 100)
    chain.append(Block(1, [coinbase], chain[-1].hash, timestamp=1000.0))
    chain[1].transactions[0].outputs[0].amount = 999
    ok, msg = validate_chain(chain)
    assert not ok
    assert "篡改" in msg
