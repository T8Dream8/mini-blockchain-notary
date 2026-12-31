import hashlib
import json

from src.block import Block, create_genesis_block, validate_chain
from src.merkle import (
    build_tree,
    get_proof,
    leaf_hash,
    merkle_root,
    node_hash,
    verify_proof,
)
from src.transaction import Transaction, TxInput, TxOutput


def make_txs(n=4):
    """生成 n 笔普通字符串交易，方便测试。"""
    return [f"tx-{i}" for i in range(n)]


def make_real_transactions():
    """1 笔创币交易 + 3 笔转账交易，共 4 笔。"""
    coinbase = Transaction.create_coinbase("alice_address", 100)
    t1 = Transaction([TxInput(coinbase.tx_id, 0)], [TxOutput("bob_address", 60), TxOutput("alice_address", 40)])
    t2 = Transaction([TxInput(coinbase.tx_id, 1)], [TxOutput("carol_address", 40)])
    t3 = Transaction([TxInput(coinbase.tx_id, 2)], [TxOutput("dave_address", 40)])
    return [coinbase, t1, t2, t3]


def test_leaf_hash_is_64_hex_and_deterministic():
    h = leaf_hash("tx-0")
    assert len(h) == 64
    int(h, 16)
    assert h == leaf_hash("tx-0")


def test_leaf_and_node_use_domain_separation():
    # 叶子加了 0x00 前缀，内部节点加了 0x01 前缀，不会和直接哈希混淆
    assert leaf_hash("x") != hashlib.sha256(b"x").hexdigest()
    a, b = leaf_hash("tx-a"), leaf_hash("tx-b")
    assert node_hash(a, b) != hashlib.sha256(bytes.fromhex(a + b)).hexdigest()


def test_single_tx_root_equals_leaf_hash():
    assert merkle_root(["only"]) == leaf_hash("only")
    assert len(build_tree(["only"])) == 1


def test_two_tx_root_matches_formula():
    txs = make_txs(2)
    expected = node_hash(leaf_hash(txs[0]), leaf_hash(txs[1]))
    assert merkle_root(txs) == expected


def test_four_tx_root_matches_manual_tree():
    txs = make_txs(4)
    leaves = [leaf_hash(t) for t in txs]
    left = node_hash(leaves[0], leaves[1])
    right = node_hash(leaves[2], leaves[3])
    assert merkle_root(txs) == node_hash(left, right)
    # 4 笔交易一共 3 层：叶子层、中间层、根层
    assert len(build_tree(txs)) == 3


def test_order_matters():
    txs = make_txs(4)
    swapped = txs[:]
    swapped[0], swapped[1] = swapped[1], swapped[0]
    assert merkle_root(txs) != merkle_root(swapped)


def test_change_any_tx_changes_root():
    txs = make_txs(4)
    base = merkle_root(txs)
    for i in range(4):
        changed = txs[:]
        changed[i] = changed[i] + "-changed"
        assert merkle_root(changed) != base


def test_odd_number_duplicates_last_leaf():
    txs = make_txs(3)
    leaves = [leaf_hash(t) for t in txs]
    expected = node_hash(node_hash(leaves[0], leaves[1]), node_hash(leaves[2], leaves[2]))
    assert merkle_root(txs) == expected


def test_empty_root_and_tree():
    assert merkle_root([]) == "0" * 64
    assert build_tree([]) == []


def test_proof_valid_for_every_index_and_size():
    for n in range(1, 8):
        txs = make_txs(n)
        root = merkle_root(txs)
        for i in range(n):
            proof = get_proof(txs, i)
            assert verify_proof(txs[i], proof, root), f"n={n}, index={i} 验证失败"


def test_proof_works_with_real_transaction_objects():
    txs = make_real_transactions()
    root = merkle_root(txs)
    assert len(root) == 64
    for i, tx in enumerate(txs):
        proof = get_proof(txs, i)
        assert verify_proof(tx, proof, root)


def test_duplicate_transactions_still_verify():
    txs = ["same", "same", "same"]
    root = merkle_root(txs)
    for i in range(3):
        assert verify_proof(txs[i], get_proof(txs, i), root)


def test_wrong_tx_fails_proof():
    txs = make_txs(4)
    root = merkle_root(txs)
    proof = get_proof(txs, 0)
    assert not verify_proof("伪造的交易", proof, root)


def test_tampered_proof_fails():
    txs = make_txs(4)
    root = merkle_root(txs)
    proof = get_proof(txs, 0)

    bad_hash = proof[:]
    first = dict(bad_hash[0])
    first["hash"] = ("0" if first["hash"][0] != "0" else "1") + first["hash"][1:]
    bad_hash[0] = first
    assert not verify_proof(txs[0], bad_hash, root)

    bad_side = proof[:]
    second = dict(bad_side[0])
    second["side"] = "left" if second["side"] == "right" else "right"
    bad_side[0] = second
    assert not verify_proof(txs[0], bad_side, root)


def test_wrong_root_fails():
    txs = make_txs(4)
    proof = get_proof(txs, 1)
    assert not verify_proof(txs[1], proof, "f" * 64)


def test_proof_length_is_logarithmic():
    for n in range(1, 9):
        txs = make_txs(n)
        expected_len = (n - 1).bit_length()  # 等价于 ceil(log2(n))
        assert len(get_proof(txs, 0)) == expected_len


def test_proof_json_roundtrip():
    txs = make_txs(5)
    root = merkle_root(txs)
    proof = get_proof(txs, 3)
    restored = json.loads(json.dumps(proof))
    assert verify_proof(txs[3], restored, root)


def test_get_proof_out_of_range_raises():
    txs = make_txs(3)
    for bad in (-1, 3):
        try:
            get_proof(txs, bad)
            assert False, "越界应该抛 IndexError"
        except IndexError:
            pass


def test_invalid_proof_side_raises():
    txs = make_txs(2)
    bad_proof = [{"hash": leaf_hash(txs[1]), "side": "up"}]
    try:
        verify_proof(txs[0], bad_proof, merkle_root(txs))
        assert False, "非法 side 应该抛 ValueError"
    except ValueError:
        pass


def test_block_merkle_root_and_proof_integration():
    chain = [create_genesis_block()]
    txs = make_real_transactions()
    block = Block(1, txs, chain[-1].hash, timestamp=1000.0)
    chain.append(block)

    # 区块头里的 merkle_root 就是交易列表算出来的 Merkle 根
    assert block.merkle_root == merkle_root(txs)
    # 任意一笔交易都能用区块头里的根哈希自证清白
    for i, tx in enumerate(txs):
        assert verify_proof(tx, get_proof(txs, i), block.merkle_root)
    # 伪造的交易无法通过验证
    assert not verify_proof("伪造交易", get_proof(txs, 0), block.merkle_root)

    ok, msg = validate_chain(chain)
    assert ok, msg


def test_tamper_transaction_breaks_merkle_root_detection():
    genesis = create_genesis_block()
    txs = make_real_transactions()
    block = Block(1, txs, genesis.hash, timestamp=1000.0)
    old_root = block.merkle_root

    block.transactions[1].outputs[0].amount = 999
    assert block.merkle_root != block._calc_merkle_root()
    assert old_root != block._calc_merkle_root()
    ok, msg = validate_chain([genesis, block])
    assert not ok
    assert "篡改" in msg
