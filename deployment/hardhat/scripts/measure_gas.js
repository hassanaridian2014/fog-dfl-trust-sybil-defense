const fs = require("fs");
function b32(text) { return ethers.keccak256(ethers.toUtf8Bytes(text)); }
async function main() {
  const [admin, fog] = await ethers.getSigners();
  const TrustContract = await ethers.getContractFactory("TrustContract");
  const contract = await TrustContract.deploy();
  await contract.waitForDeployment();
  const deploymentReceipt = await contract.deploymentTransaction().wait();
  await (await contract.setFogAuthorization(fog.address, true)).wait();
  const fogId = b32("fog_0"), modelHash = b32("model_dfl.pt"), root = b32("merkle_root_demo");
  const r1 = await (await contract.connect(fog).updateTrust(b32("device_trusted"), fogId, 8500, 1, root, modelHash, 1)).wait();
  const r2 = await (await contract.connect(fog).updateTrust(b32("device_high_risk"), fogId, 1800, 4, root, modelHash, 4)).wait();
  const results = {deploymentGasUsed: deploymentReceipt.gasUsed.toString(), trustedUpdateGasUsed: r1.gasUsed.toString(), quarantineUpdateGasUsed: r2.gasUsed.toString(), receipts: {deployment: deploymentReceipt.hash, trustedUpdate: r1.hash, quarantineUpdate: r2.hash}};
  fs.writeFileSync("hardhat_gas_results.json", JSON.stringify(results, null, 2));
  fs.writeFileSync("transaction_receipts.json", JSON.stringify(results.receipts, null, 2));
  console.log(results);
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
