# 迷你区块链存证系统（mini-blockchain-notary）

一个从零手写的区块链存证学习项目，用来准备中原工学院网络空间安全学院（网络安全区块链方向）研究生复试。项目用 Python 实现，逐模块推进，每个模块都配单元测试。

当前进度：**模块 1 已完成（v0.1）**；**模块 2 进行中**，已完成 ECDSA 密钥对、公钥哈希和地址生成，交易签名与验签待补。

## 模块 1 已实现功能

- 区块 `Block`：区块头（index、timestamp、prev_hash、merkle_root、nonce）+ 区块体（交易列表）
- 区块哈希：对区块头做确定性 JSON 序列化后计算 SHA-256
- 创世块：固定内容和时间戳，保证每次生成结果完全一致
- 交易 `Transaction`：UTXO 模型，`TxInput` 引用前序输出，`TxOutput` 记录地址和金额
- 交易指纹 `tx_id`：只对输入引用和输出求哈希，不包含签名，方便后续接入 ECDSA
- 篡改检测：`Transaction.from_dict` 校验内容与 `tx_id` 是否一致
- Merkle 树：叶子/内部节点前缀区分（0x00 / 0x01）、奇数节点复制最后一个、根哈希、包含证明生成与验证，证明长度 O(log n)
- 整链校验 `validate_chain`：序号连续、前哈希衔接、交易根匹配、区块头哈希匹配

## 模块 2 已实现功能（进行中）

- 基于 secp256k1 曲线生成 ECDSA 密钥对，私钥 32 字节，公钥 33 字节压缩格式
- 从已有私钥恢复钱包，并校验长度和数值范围（1 到曲线阶减 1）
- 公钥哈希 hash160：SHA-256 后再做 RIPEMD-160，得到 20 字节摘要
- 地址生成：版本字节 0x00 + hash160，经 Base58Check 编码，以 1 开头
- 地址格式校验：校验 Base58 字符、校验和、长度和版本字节
- 纯手写 Base58 / Base58Check 编解码

## 目录结构

```
mini-blockchain-notary/
├── architecture-v1.png     # 系统架构图 v1
├── README.md
├── requirements.txt        # 依赖：ecdsa、pytest
├── src/
│   ├── __init__.py
│   ├── block.py            # 区块、创世块、整链校验
│   ├── transaction.py      # TxInput、TxOutput、Transaction
│   ├── merkle.py           # Merkle 树构建、根哈希、证明
│   └── wallet.py           # ECDSA 钱包、公钥哈希、Base58Check 地址
└── tests/
    ├── test_block.py
    ├── test_block_with_tx.py
    ├── test_transaction.py
    ├── test_merkle.py
    └── test_wallet.py
```

## 运行方式

首次使用先安装依赖（虚拟环境已激活时）：

```powershell
pip install -r requirements.txt
```

在项目目录下激活虚拟环境（Windows PowerShell）：

```powershell
.\.venv\Scripts\Activate.ps1
```

运行全部测试：

```powershell
python -m pytest -q
```

运行演示脚本：

```powershell
python src\block.py
python src\transaction.py
python src\wallet.py
```

## 设计要点

1. 哈希的确定性：所有序列化统一使用 `sort_keys=True`、固定分隔符 `(",", ":")`，同内容必得同哈希。
2. 防第二原像攻击：Merkle 树叶子加 `0x00` 前缀，内部节点加 `0x01` 前缀。
3. 交易指纹与签名分离：`tx_id` 不含签名，后续钱包模块补上签名不会改变交易 ID。
4. 篡改可定位：整链校验会返回具体原因，例如“第 1 个区块交易被篡改”或“链断了”。
5. 私钥不泄露：钱包对象的打印输出只显示地址，不包含私钥。
6. 地址自带校验和：Base58Check 的双 SHA-256 前 4 字节校验和能发现输错一个字符的地址。

## 后续计划

- 模块 2（续）：用私钥对交易签名、用公钥验签，把签名写入 TxInput.signature
- 模块 3：PoW 挖矿、难度调整、交易池、P2P 三节点同步与最长链
- 模块 4：Flask 存证应用（上传哈希上链、查询验真）
- 模块 5：攻击实验（51% 分叉回滚、重放攻击、女巫攻击）与 Solidity 合约漏洞
- 模块 6（选做）：Hyperledger Fabric 联盟链
