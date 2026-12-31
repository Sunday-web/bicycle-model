// 从项目外安装 gltf-validator，通过 NODE_PATH 调用，避免改变网页依赖。
const fs = require('node:fs')
const path = require('node:path')
const validator = require('gltf-validator')
const folder = path.resolve(__dirname, '../../models/giant/enviliv-unicorn/display/v1')
const uri = 'EnviLiv-Unicorn.glb'
const bytes = fs.readFileSync(path.join(folder, uri))
validator.validateBytes(new Uint8Array(bytes), { uri, maxIssues: 100 }).then(report => {
  fs.writeFileSync(path.join(folder, 'gltf-validator.json'), JSON.stringify(report, null, 2) + '\n')
  const { numErrors, numWarnings, numInfos } = report.issues
  console.log({ numErrors, numWarnings, numInfos })
  if (numErrors || numWarnings) process.exitCode = 1
}).catch(error => {
  console.error(error)
  process.exitCode = 1
})
