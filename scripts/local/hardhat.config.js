require('@nomicfoundation/hardhat-ethers');require('@fhevm/hardhat-plugin');
const {subtask}=require('hardhat/config');const {TASK_COMPILE_SOLIDITY_GET_SOLC_BUILD}=require('hardhat/builtin-tasks/task-names');
subtask(TASK_COMPILE_SOLIDITY_GET_SOLC_BUILD,async()=>({compilerPath:require.resolve('solc/soljson.js'),isSolcJs:true,version:'0.8.28',longVersion:'0.8.28+commit.7893614a'}));
module.exports={solidity:{version:'0.8.28',settings:{evmVersion:'cancun',optimizer:{enabled:true,runs:200}}}};
