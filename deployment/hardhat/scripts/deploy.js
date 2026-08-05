const fs = require("fs");
const path = require("path");

async function main() {
  const [deployer] = await ethers.getSigners();
  const Factory = await ethers.getContractFactory("TrustContract");
  const contract = await Factory.deploy();
  await contract.waitForDeployment();
  const address = await contract.getAddress();

  const artifact = await artifacts.readArtifact("TrustContract");
  const root = process.env.OUTPUT_ROOT || path.resolve(__dirname, "../..");
  fs.writeFileSync(path.join(root, "contract_address.txt"), address + "\n");
  fs.writeFileSync(
    path.join(root, "TrustContractABI.json"),
    JSON.stringify(artifact.abi, null, 2)
  );
  fs.writeFileSync(
    path.join(root, "blockchain_deployment.json"),
    JSON.stringify({
      contractAddress: address,
      deployer: deployer.address,
      chainId: (await ethers.provider.getNetwork()).chainId.toString()
    }, null, 2)
  );
  console.log("TrustContract deployed:", address);
  console.log("Authorized fog account:", deployer.address);
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
