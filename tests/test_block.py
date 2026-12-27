from src.block import Block, create_genesis_block, validate_chain


def make_chain(n=3):
    chain = [create_genesis_block()]
    for i in range(1, n):
        chain.append(Block(i, [f"tx-{i}"], chain[-1].hash, timestamp=1000.0 + i))
    return chain


def test_genesis_block():
    g = create_genesis_block()
    assert g.index == 0
    assert g.prev_hash == "0" * 64
    assert len(g.hash) == 64
    ok, _ = validate_chain([g])
    assert ok


def test_same_content_same_hash():
    a = Block(1, ["tx-1"], "a" * 64, timestamp=1000.0)
    b = Block(1, ["tx-1"], "a" * 64, timestamp=1000.0)
    assert a.hash == b.hash


def test_different_content_different_hash():
    a = Block(1, ["tx-1"], "a" * 64, timestamp=1000.0)
    b = Block(1, ["tx-2"], "a" * 64, timestamp=1000.0)
    assert a.hash != b.hash


def test_valid_chain():
    ok, msg = validate_chain(make_chain())
    assert ok, msg


def test_tamper_transaction_detected():
    chain = make_chain()
    chain[1].transactions.append("转账给黑客 100 万")
    ok, msg = validate_chain(chain)
    assert not ok
    assert "篡改" in msg


def test_tamper_header_detected():
    chain = make_chain()
    chain[1].timestamp += 1
    ok, msg = validate_chain(chain)
    assert not ok
    assert "篡改" in msg


def test_break_link_detected():
    chain = make_chain()
    chain[2].prev_hash = "f" * 64
    chain[2].hash = chain[2].compute_hash()
    ok, msg = validate_chain(chain)
    assert not ok
    assert "链断了" in msg
