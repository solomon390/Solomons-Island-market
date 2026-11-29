// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {ERC1155} from "@openzeppelin/contracts/token/ERC1155/ERC1155.sol";
import {ERC1155Supply} from "@openzeppelin/contracts/token/ERC1155/extensions/ERC1155Supply.sol";

/// @notice Server-settled item ledger for Solomon's Island Market.
/// @dev Game items use IDs 0..7. Licence IDs are domain-separated hashes.
contract SolomonIslandEconomy is ERC1155Supply, AccessControl {
    bytes32 public constant SETTLER_ROLE = keccak256("SETTLER_ROLE");
    uint256 public constant ITEM_COUNT = 8;
    uint256 public constant MAX_CHANGES = 100;

    struct Change {
        address account;
        uint256 tokenId;
        int256 delta;
    }

    mapping(bytes32 => uint256) private _worldRevisions;
    mapping(address => bytes32) private _walletWorlds;
    mapping(bytes32 => address) private _businessOwners;
    mapping(uint256 => bool) private _licenceTokens;

    event WorldSettled(bytes32 indexed worldHash, string worldId, uint256 revision);

    error InvalidWorld();
    error TooManyChanges();
    error UnknownItem();
    error InvalidAccount();
    error WalletBoundToAnotherWorld();
    error LicenceAlreadyIssued();
    error LicenceNotTransferable();

    constructor(address admin, address relayer) ERC1155("") {
        require(admin != address(0) && relayer != address(0), "Invalid role account");
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(SETTLER_ROLE, relayer);
    }

    /// @notice Atomically applies one authoritative game checkpoint.
    /// @return applied False for an old/replayed revision; no event is emitted then.
    function settleWorld(
        string calldata worldId,
        uint256 revision,
        Change[] calldata changes,
        address licenceOwner
    ) external onlyRole(SETTLER_ROLE) returns (bool applied) {
        uint256 length = bytes(worldId).length;
        if (length == 0 || length > 64) revert InvalidWorld();
        if (changes.length > MAX_CHANGES) revert TooManyChanges();

        bytes32 worldHash = keccak256(bytes(worldId));
        if (revision <= _worldRevisions[worldHash]) return false;

        for (uint256 i; i < changes.length; ++i) {
            Change calldata change = changes[i];
            if (change.tokenId >= ITEM_COUNT) revert UnknownItem();
            if (change.account == address(0)) revert InvalidAccount();
            _bindWallet(change.account, worldHash);
            if (change.delta == 0) continue;

            uint256 amount = change.delta < 0
                ? uint256(-(change.delta + 1)) + 1
                : uint256(change.delta);
            if (change.delta > 0) _mint(change.account, change.tokenId, amount, "");
            else _burn(change.account, change.tokenId, amount);
        }

        if (licenceOwner != address(0)) {
            _bindWallet(licenceOwner, worldHash);
            address existing = _businessOwners[worldHash];
            if (existing != address(0) && existing != licenceOwner) revert LicenceAlreadyIssued();
            if (existing == address(0)) {
                uint256 tokenId = licenceTokenId(worldId);
                _businessOwners[worldHash] = licenceOwner;
                _licenceTokens[tokenId] = true;
                _mint(licenceOwner, tokenId, 1, "");
            }
        }

        _worldRevisions[worldHash] = revision;
        emit WorldSettled(worldHash, worldId, revision);
        return true;
    }

    function worldRevision(string calldata worldId) external view returns (uint256) {
        return _worldRevisions[keccak256(bytes(worldId))];
    }

    function walletWorld(address wallet) external view returns (bytes32) {
        return _walletWorlds[wallet];
    }

    function businessOwner(string calldata worldId) external view returns (address) {
        return _businessOwners[keccak256(bytes(worldId))];
    }

    function licenceTokenId(string calldata worldId) public pure returns (uint256) {
        return uint256(keccak256(abi.encodePacked("trading-post:", worldId)));
    }

    function supportsInterface(bytes4 interfaceId)
        public
        view
        override(ERC1155, AccessControl)
        returns (bool)
    {
        return super.supportsInterface(interfaceId);
    }

    function _bindWallet(address wallet, bytes32 worldHash) private {
        bytes32 assigned = _walletWorlds[wallet];
        if (assigned == bytes32(0)) _walletWorlds[wallet] = worldHash;
        else if (assigned != worldHash) revert WalletBoundToAnotherWorld();
    }

    function _update(address from, address to, uint256[] memory ids, uint256[] memory values)
        internal
        override
    {
        if (from != address(0) && to != address(0)) {
            for (uint256 i; i < ids.length; ++i) {
                if (_licenceTokens[ids[i]]) revert LicenceNotTransferable();
            }
        }
        super._update(from, to, ids, values);
    }
}
