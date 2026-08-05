// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract TrustContract {
    address public admin;
    struct TrustRecord {
        bytes32 deviceHash;
        bytes32 fogId;
        uint16 trustScore;
        uint8 severity;
        bytes32 merkleRoot;
        bytes32 modelHash;
        uint256 timestamp;
        uint8 decision;
    }
    mapping(address => bool) public authorizedFog;
    mapping(bytes32 => TrustRecord) public trustRecords;
    mapping(bytes32 => bool) public blacklisted;
    event FogAuthorizationUpdated(address indexed fog, bool status);
    event TrustUpdated(bytes32 indexed deviceHash, bytes32 indexed fogId, uint16 trustScore, uint8 severity, bytes32 merkleRoot, uint8 decision);
    event DeviceBlacklisted(bytes32 indexed deviceHash, uint8 severity);
    modifier onlyAdmin() { require(msg.sender == admin, "not admin"); _; }
    modifier onlyAuthorizedFog() { require(authorizedFog[msg.sender], "not authorized fog"); _; }
    constructor() { admin = msg.sender; authorizedFog[msg.sender] = true; }
    function setFogAuthorization(address fog, bool status) external onlyAdmin { authorizedFog[fog] = status; emit FogAuthorizationUpdated(fog, status); }
    function updateTrust(bytes32 _deviceHash, bytes32 _fogId, uint16 _trustScore, uint8 _severity, bytes32 _merkleRoot, bytes32 _modelHash, uint8 _decision) external onlyAuthorizedFog {
        trustRecords[_deviceHash] = TrustRecord(_deviceHash, _fogId, _trustScore, _severity, _merkleRoot, _modelHash, block.timestamp, _decision);
        if (_decision >= 4 || _severity >= 4) { blacklisted[_deviceHash] = true; emit DeviceBlacklisted(_deviceHash, _severity); }
        emit TrustUpdated(_deviceHash, _fogId, _trustScore, _severity, _merkleRoot, _decision);
    }
    function isBlacklisted(bytes32 _deviceHash) external view returns (bool) { return blacklisted[_deviceHash]; }
}
