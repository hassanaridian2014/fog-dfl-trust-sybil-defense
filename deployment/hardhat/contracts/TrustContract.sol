// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract TrustContract {
    address public owner;
    mapping(address => bool) public authorizedFogs;
    mapping(bytes32 => address) public deviceFog;

    struct TrustRecord {
        bytes32 fogId;
        uint16 trustScoreBps;
        uint8 trustState;
        bytes32 merkleRoot;
        bytes32 modelHash;
        uint64 updatedAt;
    }

    mapping(bytes32 => TrustRecord) public trustRecords;

    event FogAuthorizationChanged(address indexed fog, bool authorized);
    event DeviceBound(bytes32 indexed deviceId, address indexed fog);
    event TrustUpdated(
        bytes32 indexed deviceId, bytes32 indexed fogId, uint16 trustScoreBps,
        uint8 trustState, bytes32 merkleRoot, bytes32 modelHash
    );
    event BatchAnchored(
        bytes32 indexed merkleRoot, bytes32 indexed modelHash,
        uint256 recordCount, address indexed fog
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "owner only");
        _;
    }

    modifier onlyFog() {
        require(authorizedFogs[msg.sender], "unauthorized fog");
        _;
    }

    constructor() {
        owner = msg.sender;
        authorizedFogs[msg.sender] = true;
    }

    function setFogAuthorization(address fog, bool authorized) external onlyOwner {
        authorizedFogs[fog] = authorized;
        emit FogAuthorizationChanged(fog, authorized);
    }

    function bindDevice(bytes32 deviceId, address fog) external onlyOwner {
        require(authorizedFogs[fog], "fog not authorized");
        deviceFog[deviceId] = fog;
        emit DeviceBound(deviceId, fog);
    }

    function updateTrust(
        bytes32 deviceId,
        bytes32 fogId,
        uint16 trustScoreBps,
        uint8 trustState,
        bytes32 merkleRoot,
        bytes32 modelHash
    ) external onlyFog {
        require(deviceFog[deviceId] == msg.sender, "device-fog binding mismatch");
        require(trustScoreBps <= 10000, "invalid score");
        trustRecords[deviceId] = TrustRecord(
            fogId, trustScoreBps, trustState, merkleRoot, modelHash, uint64(block.timestamp)
        );
        emit TrustUpdated(
            deviceId, fogId, trustScoreBps, trustState, merkleRoot, modelHash
        );
    }

    function anchorBatch(
        bytes32 merkleRoot, bytes32 modelHash, uint256 recordCount
    ) external onlyFog {
        require(recordCount > 0, "empty batch");
        emit BatchAnchored(merkleRoot, modelHash, recordCount, msg.sender);
    }
}
