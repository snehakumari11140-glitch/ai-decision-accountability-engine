// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

/// Append-only list of audit chain hashes, one list per organization.
/// Only hashes are stored, never decision data.
contract AuditCheckpoint is Ownable {
    struct Checkpoint {
        uint64 sequence;
        uint64 storedAt;
        bytes32 entryHash;
    }

    mapping(bytes32 organization => Checkpoint[]) private checkpoints;

    event CheckpointStored(bytes32 indexed organization, uint64 sequence, bytes32 entryHash);

    error EmptyHash();
    error SequenceNotIncreasing(uint64 last, uint64 given);

    constructor() Ownable(msg.sender) {}

    /// There is deliberately no function to change or remove a checkpoint.
    function store(bytes32 organization, uint64 sequence, bytes32 entryHash) external onlyOwner {
        if (entryHash == bytes32(0)) revert EmptyHash();
        Checkpoint[] storage list = checkpoints[organization];
        uint64 last = list.length == 0 ? 0 : list[list.length - 1].sequence;
        if (sequence <= last) revert SequenceNotIncreasing(last, sequence);

        list.push(Checkpoint(sequence, uint64(block.timestamp), entryHash));
        emit CheckpointStored(organization, sequence, entryHash);
    }

    function all(bytes32 organization) external view returns (Checkpoint[] memory) {
        return checkpoints[organization];
    }
}