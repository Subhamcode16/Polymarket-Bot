from web3 import Web3

rpc = 'https://polygon-bor-rpc.publicnode.com'
w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 15}))
wallet = Web3.to_checksum_address('0xb6ACE961639ac2fe7F10eE2f6a97140b565E0d1f')

matic = w3.from_wei(w3.eth.get_balance(wallet), 'ether')
print('Block  :', w3.eth.block_number)
print('Wallet :', wallet)
print('MATIC  :', float(matic))

usdc_addr = Web3.to_checksum_address('0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174')
abi = [{'name':'balanceOf','type':'function','inputs':[{'name':'account','type':'address'}],'outputs':[{'name':'','type':'uint256'}],'stateMutability':'view'}]
contract = w3.eth.contract(address=usdc_addr, abi=abi)
bal = contract.functions.balanceOf(wallet).call()
print('USDC   :', bal / 1e6)

# Also check allowances for all 3 contracts
CONTRACTS = {
    'CTF Exchange':          '0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E',
    'Neg Risk CTF Exchange': '0xC5d563A36AE78145C45a50134d48A1215220f80a',
    'Neg Risk Adapter':      '0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296',
}
allow_abi = [{'name':'allowance','type':'function','inputs':[{'name':'owner','type':'address'},{'name':'spender','type':'address'}],'outputs':[{'name':'','type':'uint256'}],'stateMutability':'view'}]
usdc_c = w3.eth.contract(address=usdc_addr, abi=allow_abi)
print()
for name, addr in CONTRACTS.items():
    a = usdc_c.functions.allowance(wallet, Web3.to_checksum_address(addr)).call()
    print('Allowance', name, ':', a)
