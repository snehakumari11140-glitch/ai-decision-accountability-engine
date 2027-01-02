import { network } from "hardhat";

const { ethers } = await network.create();

const contract = await ethers.deployContract("AuditCheckpoint");
await contract.waitForDeployment();

console.log(`CHECKPOINT_CONTRACT_ADDRESS=${await contract.getAddress()}`);