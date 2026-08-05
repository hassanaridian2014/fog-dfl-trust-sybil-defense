require("@nomicfoundation/hardhat-toolbox");
module.exports = {
  solidity: "0.8.20",
  networks: {
    localhost: { url: "http://hardhat:8545" },
    host: { url: "http://127.0.0.1:8545" }
  }
};
