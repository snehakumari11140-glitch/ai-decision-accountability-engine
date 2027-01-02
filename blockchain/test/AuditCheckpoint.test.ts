import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { network } from "hardhat";

const { ethers } = await network.create();

const ORG = ethers.id("org-1");
const OTHER = ethers.id("org-2");
const HASH = ethers.id("entry");

async function deploy() {
  return ethers.deployContract("AuditCheckpoint");
}

describe("AuditCheckpoint", () => {
  it("stores checkpoints separately for each organization", async () => {
    const contract = await deploy();

    await (await contract.store(ORG, 3n, HASH)).wait();

    const stored = await contract.all(ORG);
    assert.equal(stored.length, 1);
    assert.equal(stored[0].sequence, 3n);
    assert.equal(stored[0].entryHash, HASH);
    assert.equal((await contract.all(OTHER)).length, 0);
  });

  it("refuses a sequence that does not increase", async () => {
    const contract = await deploy();
    await (await contract.store(ORG, 3n, HASH)).wait();

    await assert.rejects(contract.store(ORG, 3n, HASH), /SequenceNotIncreasing/);
  });

  it("refuses an empty hash", async () => {
    const contract = await deploy();

    await assert.rejects(contract.store(ORG, 1n, ethers.ZeroHash), /EmptyHash/);
  });

  it("lets only the owner store", async () => {
    const contract = await deploy();
    const [, stranger] = await ethers.getSigners();

    await assert.rejects(
      contract.connect(stranger).getFunction("store")(ORG, 1n, HASH),
      /OwnableUnauthorizedAccount/,
    );
  });
});