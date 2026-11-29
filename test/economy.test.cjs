const {test} = require('node:test');
const assert = require('node:assert/strict');
const {ethers} = require('hardhat');

async function fixture() {
  const [admin, relayer, player, merchant, other, attacker] = await ethers.getSigners();
  const Economy = await ethers.getContractFactory('SolomonIslandEconomy');
  const contract = await Economy.deploy(admin.address, relayer.address);
  await contract.waitForDeployment();
  return {contract, admin, relayer, player, merchant, other, attacker};
}
const change = (account, tokenId, delta) => ({account, tokenId, delta});
async function settledEvents(contract, receipt) {
  return receipt.logs.map(log => {
    try { return contract.interface.parseLog(log); } catch { return null; }
  }).filter(event => event?.name === 'WorldSettled');
}

test('only the settlement relayer can apply signed item deltas and supply is conserved', async () => {
  const {contract, relayer, player, attacker} = await fixture();
  await assert.rejects(
    contract.connect(attacker).settleWorld('island', 1, [change(player.address, 1, 10)], ethers.ZeroAddress),
    error => error.message.includes('AccessControlUnauthorizedAccount')
  );
  await (await contract.connect(relayer).settleWorld('island', 1, [
    change(player.address, 1, 10), change(player.address, 0, 5000)
  ], ethers.ZeroAddress)).wait();
  assert.equal(await contract.balanceOf(player.address, 1), 10n);
  assert.equal(await contract.getFunction('totalSupply(uint256)')(1), 10n);
  await (await contract.connect(relayer).settleWorld('island', 2, [change(player.address, 1, -3)], ethers.ZeroAddress)).wait();
  assert.equal(await contract.balanceOf(player.address, 1), 7n);
  assert.equal(await contract.getFunction('totalSupply(uint256)')(1), 7n);
});

test('insufficient balances and unknown items roll back the entire checkpoint', async () => {
  const {contract, relayer, player, merchant} = await fixture();
  await (await contract.connect(relayer).settleWorld('island', 1, [change(player.address, 1, 10)], ethers.ZeroAddress)).wait();
  await assert.rejects(
    contract.connect(relayer).settleWorld('island', 2, [change(merchant.address, 2, 100), change(player.address, 1, -11)], ethers.ZeroAddress),
    error => error.message.includes('ERC1155InsufficientBalance')
  );
  assert.equal(await contract.getFunction('totalSupply(uint256)')(2), 0n);
  assert.equal(await contract.balanceOf(player.address, 1), 10n);
  await assert.rejects(
    contract.connect(relayer).settleWorld('island', 2, [change(player.address, 8, 1)], ethers.ZeroAddress),
    error => error.message.includes('UnknownItem')
  );
});

test('world IDs, account addresses and the 100-change limit are enforced', async () => {
  const {contract, relayer, player} = await fixture();
  await assert.rejects(contract.connect(relayer).settleWorld('', 1, [], ethers.ZeroAddress), /InvalidWorld/);
  await assert.rejects(contract.connect(relayer).settleWorld('x'.repeat(65), 1, [], ethers.ZeroAddress), /InvalidWorld/);
  await assert.rejects(contract.connect(relayer).settleWorld('island', 1, [change(ethers.ZeroAddress, 0, 1)], ethers.ZeroAddress), /InvalidAccount/);
  const changes = Array.from({length: 101}, () => change(player.address, 0, 0));
  await assert.rejects(contract.connect(relayer).settleWorld('island', 1, changes, ethers.ZeroAddress), /TooManyChanges/);
  await (await contract.connect(relayer).settleWorld('island', 1, changes.slice(0, 100), ethers.ZeroAddress)).wait();
  assert.equal(await contract.worldRevision('island'), 1n);
});

test('managed wallets cannot be reused by another world', async () => {
  const {contract, relayer, player} = await fixture();
  await (await contract.connect(relayer).settleWorld('first', 1, [change(player.address, 0, 1)], ethers.ZeroAddress)).wait();
  const expected = ethers.keccak256(ethers.toUtf8Bytes('first'));
  assert.equal(await contract.walletWorld(player.address), expected);
  await assert.rejects(
    contract.connect(relayer).settleWorld('second', 1, [change(player.address, 0, 1)], ethers.ZeroAddress),
    /WalletBoundToAnotherWorld/
  );
  assert.equal(await contract.worldRevision('second'), 0n);
});

test('replayed revisions are no-ops and emit no WorldSettled event', async () => {
  const {contract, relayer, player} = await fixture();
  await (await contract.connect(relayer).settleWorld('island', 2, [change(player.address, 1, 10)], ethers.ZeroAddress)).wait();
  const args = ['island', 2, [change(player.address, 1, 99)], ethers.ZeroAddress];
  assert.equal(await contract.connect(relayer).settleWorld.staticCall(...args), false);
  const receipt = await (await contract.connect(relayer).settleWorld(...args)).wait();
  assert.equal((await settledEvents(contract, receipt)).length, 0);
  assert.equal(await contract.balanceOf(player.address, 1), 10n);
  const applied = await (await contract.connect(relayer).settleWorld('island', 3, [], ethers.ZeroAddress)).wait();
  const events = await settledEvents(contract, applied);
  assert.equal(events.length, 1);
  assert.equal(events[0].args.worldId, 'island');
  assert.equal(events[0].args.revision, 3n);
});

test('each world has one unique non-transferable licence and standard ERC-1155 reads', async () => {
  const {contract, relayer, player, other} = await fixture();
  await (await contract.connect(relayer).settleWorld('island', 1, [change(player.address, 0, 1)], player.address)).wait();
  const tokenId = await contract.licenceTokenId('island');
  assert.equal(await contract.balanceOf(player.address, tokenId), 1n);
  assert.equal(await contract.getFunction('totalSupply(uint256)')(tokenId), 1n);
  assert.equal(await contract.businessOwner('island'), player.address);
  await assert.rejects(
    contract.connect(player).safeTransferFrom(player.address, other.address, tokenId, 1, '0x'),
    /LicenceNotTransferable/
  );
  await assert.rejects(
    contract.connect(relayer).settleWorld('island', 2, [], other.address),
    /LicenceAlreadyIssued/
  );
  const accounts = [player.address, player.address];
  assert.deepEqual(Array.from(await contract.balanceOfBatch(accounts, [0, tokenId])), [1n, 1n]);
  await (await contract.connect(relayer).settleWorld('island', 2, [], player.address)).wait();
  assert.equal(await contract.getFunction('totalSupply(uint256)')(tokenId), 1n);
});
