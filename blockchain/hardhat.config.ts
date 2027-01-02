import hardhatEthers from "@nomicfoundation/hardhat-ethers";
import hardhatNodeTestRunner from "@nomicfoundation/hardhat-node-test-runner";
import { defineConfig } from "hardhat/config";

export default defineConfig({
  plugins: [hardhatEthers, hardhatNodeTestRunner],
  solidity: "0.8.28",
  networks: {
    // The local node started with "npm run node". No private key is needed.
    localhost: { type: "http", url: "http://127.0.0.1:8545" },
  },
});