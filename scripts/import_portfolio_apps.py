from pathlib import Path
import hashlib, subprocess, re
refs={"NCSA":"ff3cee323e1abc7d7151f17c7442f0a9df0fbac5","snips":"376c97add0928747c329acaa8582118e996f766c","bashir-benchmark":"125b1fdc1ee8f58f126157524f87f3654065325f","fine_collection":"950f06ef36c935e5f1947abad85286ad94fe5348","blackbone":"5e93f4d214b2b847571cc6542e5c4695b4cfba01","LAST":"7cedaefaa8ea26090b03042898bc7f88fb620126","non-necessarily":"5ab4c7e785a75ef9ed01546b0653f4640ab7319a"}
files={"NCSA":{"air.png":"50ecb116ec607ed217c1620d2859a3f4f43d74e2","index.html":"100f630e0b5d683c04042d785c65cc47c2e85cbb","ncsa.html":"9542f688d3fa8b55a28c9ac50aaace0a3251c2ed","ncsa.png":"bd6eaf347b9196c8931b7ba6491c3a3f67561950","ncsa_2.html":"b4f01dc84e5a6056bf0adf9cf0276931b8aed0e3","ncsa_3.html":"360d4d71cfd337e5800edc2212c1a16c8a261b7a","ncsa_4.html":"6635d3b85689cc77c5f98ae4e0a470ef17ec1489","ncsa_lobby.jpg":"fb19a62ba3f9640df478f933d9b8ac9255e7a052","ncsa_out.jpg":"d04fe78d76810f408f1afa0d2ac9a5c1c0265d1f","ncsa_video.mp4":"359193a527b86790b98a2ecbb60bf4644a4d9e54"},"snips":{"banner.png":"e3b9b084a1fda463dcbad6f9e9e471fddbc5f7ea","index.html":"0b6891aa7ba6aaee70c1c528ed78049a8bff0ea7","logo.png":"9e2b017b29c96146357d6f5cfd7254c2c3182b7a","snips.png":"83b29fb8528f71492c28d0c011c69a2b76871b6c"},"bashir-benchmark":{"NET_Hardest_200_Verified_Test.html":"b484cf7030b97b3ca5e1a2e2a193bda683b44228","index.html":"a5e4f771e0634663029eceb650fea5a7529ad77a"},"ERM":{"index.html":"bde5665f338ca52c6a91f5407d44a6b237375522"},"fine_collection":{"index.html":"a6a00cb62cca6080332e38789ed21487c2d52ec0"},"blackbone":{"CNAME":"e0c3d70bcd0acd14abb34b47e097201e64d03ff7","index.html":"6c9e0458188d08c2182409fa8fd0f32f02300e54"},"vpn":{"README.md":"9eadad97553e34257fd549dade7b9dd31d80a2b2","files.zip":"6b002970ddb418d65400f04c2504ead2a5b04a3a","wg-server-setup.sh":"21dfa7dcc397d40b034f26d61f422681aeb395bb","wgvpn_core.py":"002908753a55f5de2d2f1f09cc7ca9a090fa89e6","wgvpn_gui.py":"fe58274e161ac13f3e2e740b20917a897c2e4f65"},"LAST":{"index.html":"51f7b4ee1f56099461ef250d3a017f759a8f07a3"},"non-necessarily":{".nojekyll":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391","FONT-LICENSES.txt":"d695af09a84fce24d450303f18711782102e9205","README.md":"c9ace9436d3408508d048da1f1146df399824456","assets/cloud-funny.png":"091041371d801109cb253fda2accedb8583fe733","assets/crossword-funny":"8b137891791fe96927ad78e64b0aad7bded08bdc","assets/crossword-funny.png":"3c1d0a31cebcaee9fd49ee79b932d420446be861","assets/last.jpg":"53204c57e81ff9684311fe579ec39f710984adfe","assets/template-funny.png":"446c381eaad47a7157ead5d93f3b6af6677a31bf","cloud.html":"ddedbe779ed3a1a75fc62ba42c61a5d1d0f622c1","crossword.html":"b898bf2ddc06900e6368a5193ec94c385d0bc8e3","index.html":"80d121f0c1764277151070e90e853c40b8bec5ad","template.html":"3ded6754175e44ecf15721d7232e0b4fd90d6d20"}}
for name,ref in refs.items():
    dest=Path('site/apps')/name
    if dest.exists(): continue
    dest.mkdir()
    for path,sha in files[name].items():
        if path in ['CNAME','template.html','.nojekyll','README.md','assets/crossword-funny']: continue
        data=subprocess.check_output(['curl','-fsSL','--retry','3',f'https://raw.githubusercontent.com/ml-adnan-bashir/{name}/{ref}/{path}'])
        assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha,path
        if name=='fine_collection':
            data=re.sub(rb'const DEFAULTS=.*',b"const DEFAULTS=['Unassigned','Demo Faculty A','Demo Faculty B'];",data)
            data=re.sub(rb"password:'[^']*'",b"password:'demo'",data)
            data=data.replace(b'<form id="loginForm"',b'<p>Demo only. Use admin or user with password demo. Enter sample records only.</p><form id="loginForm"')
        if name=='blackbone':
            data=data.replace(b'<link rel="manifest" href="manifest.json">',b'')
            data=re.sub(rb"if\('serviceWorker' in navigator\)navigator.serviceWorker.register\('sw.js'\).catch\(\(\)=>\{\}\);",b'',data)
        out=dest/path
        out.parent.mkdir(exist_ok=True,parents=True)
        out.write_bytes(data)
    subprocess.run(['git','add','-f','--',str(dest)],check=True)
