# Blockchain checkpoints

An admin can copy the latest audit entry hash to the `AuditCheckpoint` contract.
Later the database is compared with every saved hash.

## What it detects

Removal or rewriting of entries up to the latest checkpoint.

## Limits

- Changes after the latest checkpoint are not covered.
- A local Hardhat node is erased on restart and is controlled by the same person
  as the database. It demonstrates the design; it is not real protection.
- A redeployed or different contract address starts with no checkpoints.
- Only local development nodes with unlocked accounts are supported.