"""Copy audit chain hashes to a smart contract, and compare them later.

The database alone cannot show that newest entries were removed or the whole
chain rebuilt. A copy kept outside the database can.
"""

import hashlib
import logging
import uuid
from dataclasses import dataclass

from web3 import Web3

from app.core.config import Settings

logger = logging.getLogger(__name__)

# Describes the two contract functions the backend calls.
ABI = [
    {
        "type": "function",
        "name": "store",
        "stateMutability": "nonpayable",
        "inputs": [
            {"name": "organization", "type": "bytes32"},
            {"name": "sequence", "type": "uint64"},
            {"name": "entryHash", "type": "bytes32"},
        ],
        "outputs": [],
    },
    {
        "type": "function",
        "name": "all",
        "stateMutability": "view",
        "inputs": [{"name": "organization", "type": "bytes32"}],
        "outputs": [
            {
                "name": "",
                "type": "tuple[]",
                "components": [
                    {"name": "sequence", "type": "uint64"},
                    {"name": "storedAt", "type": "uint64"},
                    {"name": "entryHash", "type": "bytes32"},
                ],
            }
        ],
    },
]


class CheckpointError(Exception):
    """The blockchain could not be used."""


@dataclass
class Checkpoint:
    sequence: int
    stored_at: int  # seconds since 1970, from the block
    entry_hash: str


def organization_key(organization_id: uuid.UUID) -> bytes:
    """A fixed 32-byte label, so the raw organization ID is not written on chain."""
    return hashlib.sha256(b"ade-checkpoint:" + organization_id.bytes).digest()


class CheckpointStore:
    def __init__(self, rpc_url: str, address: str):
        self.web3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 10}))
        self.contract = self.web3.eth.contract(
            address=Web3.to_checksum_address(address), abi=ABI
        )

    def read(self, organization_id: uuid.UUID) -> list[Checkpoint]:
        try:
            rows = self.contract.functions.all(organization_key(organization_id)).call()
        except Exception as error:  # web3 raises many unrelated error types
            logger.warning("Reading checkpoints failed: %s", type(error).__name__)
            raise CheckpointError("Cannot read from the blockchain")
        return [Checkpoint(sequence, at, digest.hex()) for sequence, at, digest in rows]

    def write(self, organization_id: uuid.UUID, sequence: int, entry_hash: str) -> str:
        try:
            call = self.contract.functions.store(
                organization_key(organization_id), sequence, bytes.fromhex(entry_hash)
            )
            # A local development node holds the account, so no private key is needed.
            sent = call.transact({"from": self.web3.eth.accounts[0]})
            receipt = self.web3.eth.wait_for_transaction_receipt(sent, timeout=30)
        except Exception as error:
            logger.warning("Writing a checkpoint failed: %s", type(error).__name__)
            raise CheckpointError("Cannot write to the blockchain")
        if receipt["status"] != 1:
            raise CheckpointError("The blockchain rejected the checkpoint")
        return "0x" + bytes(sent).hex()


def make_store(settings: Settings) -> CheckpointStore:
    if not settings.chain_rpc_url or not settings.checkpoint_contract_address:
        raise CheckpointError("Blockchain checkpoints are not configured")
    try:
        return CheckpointStore(settings.chain_rpc_url, settings.checkpoint_contract_address)
    except ValueError:
        raise CheckpointError("The checkpoint contract address is not valid")