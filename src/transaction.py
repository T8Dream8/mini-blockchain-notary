"""模块1：UTXO 模型的交易结构。

- TxInput：交易输入，引用之前某笔交易的某个输出，并携带签名占位
- TxOutput：交易输出，记录收款地址和金额
- Transaction：若干输入 + 若干输出

tx_id 是交易的指纹，计算时只包含输入引用和输出，不包含签名，
这样后面钱包模块补上 ECDSA 签名不会改变 tx_id。
"""

import hashlib
import json


class TxInput:
    """交易输入：钱从哪里来。指向之前某笔交易的某个输出，并带上签名。"""

    def __init__(self, prev_tx_id, output_index, signature=""):
        self.prev_tx_id = prev_tx_id      # 引用的前一笔交易的 tx_id
        self.output_index = output_index  # 引用那笔交易的第几个输出
        self.signature = signature        # 解锁签名，钱包模块写好后填进来

    def ref(self):
        """只包含“钱从哪里来”的引用，不含签名，用来计算 tx_id。"""
        return {"prev_tx_id": self.prev_tx_id, "output_index": self.output_index}

    def to_dict(self):
        return {
            "prev_tx_id": self.prev_tx_id,
            "output_index": self.output_index,
            "signature": self.signature,
        }

    def __repr__(self):
        return f"TxInput(prev={self.prev_tx_id[:8]}..., index={self.output_index})"


class TxOutput:
    """交易输出：钱到哪里去。写清楚收款地址和金额。"""

    def __init__(self, address, amount):
        if amount <= 0:
            raise ValueError("金额必须大于 0")
        self.address = address  # 收款人地址
        self.amount = amount    # 金额

    def to_dict(self):
        return {"address": self.address, "amount": self.amount}

    def __repr__(self):
        return f"TxOutput({self.address}, {self.amount})"


class Transaction:
    """一笔交易 = 若干输入 + 若干输出，tx_id 是这笔交易的指纹。"""

    def __init__(self, inputs, outputs):
        if not outputs:
            raise ValueError("交易至少要有一个输出")
        self.inputs = list(inputs)
        self.outputs = list(outputs)
        self.tx_id = self.compute_tx_id()

    def compute_tx_id(self):
        """对“输入引用 + 输出”做确定性序列化后求 SHA-256，得到 tx_id。"""
        payload = {
            "inputs": [i.ref() for i in self.inputs],
            "outputs": [o.to_dict() for o in self.outputs],
        }
        text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def is_coinbase(self):
        """判断是否是创币交易：只有一个输入，prev_tx_id 全 0，下标 -1。"""
        return (
            len(self.inputs) == 1
            and self.inputs[0].prev_tx_id == "0" * 64
            and self.inputs[0].output_index == -1
        )

    @classmethod
    def create_coinbase(cls, address, amount):
        """构造一笔创币交易（区块奖励）。"""
        return cls([TxInput("0" * 64, -1)], [TxOutput(address, amount)])

    def to_dict(self):
        """转成可 JSON 序列化的字典。"""
        return {
            "tx_id": self.tx_id,
            "inputs": [i.to_dict() for i in self.inputs],
            "outputs": [o.to_dict() for o in self.outputs],
        }

    @classmethod
    def from_dict(cls, data):
        """从字典还原交易，并校验内容与 tx_id 是否一致，不一致说明被篡改。"""
        tx = cls(
            [TxInput(**i) for i in data["inputs"]],
            [TxOutput(o["address"], o["amount"]) for o in data["outputs"]],
        )
        if tx.tx_id != data.get("tx_id", tx.tx_id):
            raise ValueError("交易内容与 tx_id 不一致，可能被篡改")
        return tx

    def __repr__(self):
        return f"Transaction(tx_id={self.tx_id[:8]}..., inputs={len(self.inputs)}, outputs={len(self.outputs)})"


if __name__ == "__main__":
    # 创币交易：系统奖励 Alice 100
    coinbase = Transaction.create_coinbase("alice_address", 100)
    print("创币交易:", coinbase)
    print("  输出:", coinbase.outputs)

    # Alice 花掉这笔钱：70 给 Bob，30 找零给自己
    tx = Transaction(
        [TxInput(coinbase.tx_id, 0)],
        [TxOutput("bob_address", 70), TxOutput("alice_address", 30)],
    )
    print("转账交易:", tx)
    print("  输入:", tx.inputs)
    print("  输出:", tx.outputs)
