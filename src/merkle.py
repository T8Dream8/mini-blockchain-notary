"""模块1：Merkle 树（构建、根哈希、交易包含证明）。

结构示意（4 笔交易）：
    root = H(H(叶子0, 叶子1), H(叶子2, 叶子3))

规则：
- 叶子哈希 = SHA256(0x00 || 交易字节)，防第二原像攻击；
- 内部节点 = SHA256(0x01 || 左孩子 || 右孩子)；
- 每层节点数为奇数时，复制最后一个节点凑成偶数；
- 证明长度是 O(log n)，轻节点不用拿到全部交易也能验证某笔交易在不在区块里。
"""

import hashlib
import json


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _tx_to_bytes(tx):
    """把交易对象或字符串统一转成字节，供叶子哈希使用。"""
    if isinstance(tx, (bytes, bytearray)):
        return bytes(tx)
    if hasattr(tx, "to_dict"):
        text = json.dumps(tx.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    else:
        text = str(tx)
    return text.encode("utf-8")


def leaf_hash(tx):
    """叶子节点哈希。加 0x00 前缀，和内部节点区分开。"""
    return _sha256(b"\x00" + _tx_to_bytes(tx))


def node_hash(left, right):
    """内部节点哈希 = SHA256(0x01 || 左孩子字节 || 右孩子字节)，参数是十六进制字符串。"""
    return _sha256(b"\x01" + bytes.fromhex(left) + bytes.fromhex(right))


def build_tree(transactions):
    """返回从叶子到根的每一层哈希：levels[0] 是叶子层，levels[-1] 是根层。

    交易为空时返回空列表。
    """
    level = [leaf_hash(tx) for tx in transactions]
    if not level:
        return []

    levels = [level]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level = level + [level[-1]]  # 奇数个时复制最后一个，凑成偶数
        level = [node_hash(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        levels.append(level)
    return levels


def merkle_root(transactions):
    """交易列表的 Merkle 根哈希。空列表返回 64 个 0。"""
    levels = build_tree(transactions)
    return levels[-1][0] if levels else "0" * 64


def get_proof(transactions, index):
    """生成第 index 笔交易的 Merkle 证明。

    返回从下到上的列表，每项是 {"hash": 兄弟哈希, "side": "left" 或 "right"}，
    side 表示兄弟节点在当前节点左边还是右边。
    """
    if index < 0 or index >= len(transactions):
        raise IndexError("交易下标越界")

    levels = build_tree(transactions)
    proof = []
    pos = index

    for level in levels[:-1]:
        if len(level) % 2 == 1:
            level = level + [level[-1]]
        sibling_index = pos ^ 1
        proof.append({
            "hash": level[sibling_index],
            "side": "left" if sibling_index < pos else "right",
        })
        pos //= 2

    return proof


def verify_proof(tx, proof, root):
    """用 tx、证明和根哈希验证交易是否属于某棵 Merkle 树。"""
    current = leaf_hash(tx)
    for step in proof:
        if step["side"] == "left":
            current = node_hash(step["hash"], current)
        elif step["side"] == "right":
            current = node_hash(current, step["hash"])
        else:
            raise ValueError("证明格式错误：side 只能是 left 或 right")
    return current == root
