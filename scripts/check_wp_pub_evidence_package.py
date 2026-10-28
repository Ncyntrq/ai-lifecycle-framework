"""GOV-EP-004 storage validation; never executes or reclassifies historical evidence.

Default validation is offline and read-only. Extraction is exclusive and uses
Windows native handles rooted in locked, non-reparse directories. Independent
M1 pins below are established before packaging, never read from provenance.
"""

from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import platform
import re
import stat
import sys
import tarfile
import zlib
from pathlib import Path, PurePosixPath
from typing import Any, cast

TASK = "GOV-EP-004"
WORK_PACKAGE = "WP-GOV-02"
SOURCE = "docs/verification-evidence/WP-PUB-01"
EVIDENCE = "docs/verification-evidence/GOV-EP-004"
MANIFEST = EVIDENCE + "/provenance.json"
PACKAGE = EVIDENCE + "/retained/WP-PUB-01-originals.tar.gz"
ADMISSION = EVIDENCE + "/source-admission.json"
ADMISSION_SHA256 = "f4ee1bb77998c5b0a3f020f505fbf54d304692427a616dec12791d0dadb1ebc3"
AUTHORITY = EVIDENCE + "/implementation-authority.json"
AUTHORITY_SHA256 = "7ce2ca51f948f09ec911782d1e7c02bbae419cdc0f625c2bb1174dbe6a21d497"
ROLE = "storage-reference-only; historical claims unchanged"
RUNTIME = {
    "python_implementation": "CPython",
    "python_version": "3.12.10",
    "zlib_compile_version": "1.3.1",
    "zlib_runtime_version": "1.3.1",
    "compression_level": 9,
    "gzip_mtime": 0,
    "gzip_os": 255,
    "gzip_xfl": 2,
    "tar_format": "USTAR",
    "tar_record_padding_bytes": 10240,
    "tar_end_zero_blocks": 2,
}

# BEGIN INDEPENDENT M1 PINS (generated once from the admitted frozen source).
PINS: dict[str, tuple[int, str, str, str]] = {
    "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/README.md": (
        7262,
        "f05fb7dcb73bb4889b2373ef8102b41007be3f6a5505e6e9385e49e2451ee314",
        "100644",
        "87407605b7e03d734cbc93f6c02c3780bb1ad6b0",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/SHA256SUMS.txt"): (
        9117,
        "4c9dc2dc449ba587a9a6f9887fbd97547a1cbdf79aba5431a97a95662ff1939b",
        "100644",
        "6af8d1eca2706fc1862726071f15476edfd8488d",
    ),
    "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/after.json": (
        241875,
        "86d3908d05c38127b9a9647d8f6a4fd2e936999d142320927ad0df82b4ae74a3",
        "100644",
        "e38038aaa8ef7afb9a60baec8a5ae1138237fb20",
    ),
    "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/before.json": (
        241875,
        "86d3908d05c38127b9a9647d8f6a4fd2e936999d142320927ad0df82b4ae74a3",
        "100644",
        "e38038aaa8ef7afb9a60baec8a5ae1138237fb20",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/candidate.json"): (
        695,
        "f01405038cd552f328e3e127796130894cb9186c14286bf8541f58e3ab47a4ed",
        "100644",
        "b4c1061db15e79c46b723261594982af497acf27",
    ),
    "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/commands.json": (
        6820,
        "1f294d1ad51b8e544db66de6b8b890e2135c05122e40d55781675b092616ac0a",
        "100644",
        "fdd33f6f2e2ac636dedc1b08e4284af734ce2d51",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/completion-assessment.json"): (
        1685,
        "da273aba76705d78569b92b7b480dbae56600d5680d7fed4288a23a22510c420",
        "100644",
        "29200366ebfa790c65f681a6ef95e6caa8ec279a",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/db-admission.json"): (
        227,
        "f48d6ac9e3d6cfa96040555af50a71829c807d7709daa089b875bcea320ab146",
        "100644",
        "043f4ac70ac799053d2b2ac606567c12e8827d75",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/docker-probe.json"): (
        653,
        "2205c6570462389085c2ce95e7c02f2f4218e7fea803531aa4b2a4de6b77281f",
        "100644",
        "65e80d6d875a9ec8780ad0aa1d139c4be300505a",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/docker-probe.stderr.log"): (
        224,
        "e9133cf10b02b0b91c8b119848513db0ac541e7c3c19681266939e4b9952f7cc",
        "100644",
        "eb90b6a1d8cec88e3c66ec4166f12e6c932ddec2",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/docker-probe.stdout.log"): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/exact-manifest.json"): (
        310579,
        "d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5",
        "100644",
        "a4580e8a6bbd92b4a94ab12582a14cfa5ee08f2a",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-inventory.json"): (
        102230,
        "d7c89ffbd9f656f03bf078d7a21887fb007152b2e7c2eadac7dd2ebd26512485",
        "100644",
        "2efa355ff6c898c004fb7789e3b01a9c1e12c707",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-preflight.json"): (
        1381,
        "43ba86795b1a3cb6d9374d792331465beb9bf2a12d812a95ff0c1941ea79ff3a",
        "100644",
        "de221461c44f1059fa61f6c40a69d88a2bf23680",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-preflight.stderr.log"): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-preflight.stdout.log"): (
        104376,
        "cdda2b886e688e58ed7363f075fcf6f6dd6cb467b674b5b222378742e01c3286",
        "100644",
        "e0b7cceaec2af867cb9a2e6f2d34d3e9f03b110c",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/exact-inventory.json"
    ): (
        102234,
        "22af2a91edd13ffbc2aa5754917da0eb17c250684c5d050d163d6ece3a97ba67",
        "100644",
        "cbaa71846273d87667bb37a86c2dd94a5dd6eb51",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/exact-postfocused.json"
    ): (
        1264,
        "3b440abfcddd4606b5923d0937381e59cc8166208116e65ac68a93c5b861ab1a",
        "100644",
        "439e2727a25e23ec49590f641f4d476687529570",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/exact-postfocused.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/exact-postfocused.stdout.log"
    ): (
        104380,
        "aaa01ed30f35e563a486abf362963d1f7facd602eec4d2b659f54b6da90b2a4f",
        "100644",
        "abc0107538af6673ca8f8fcbc4d8573747d458e2",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-qa/governance.json"): (
        580,
        "a1ae22969f689178dad6212796533439f8708328072d4dc93cf85cbc98579302",
        "100644",
        "9eef9d745b4ecbac36bab501ee6467b0003c05c6",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/governance.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/governance.stdout.log"
    ): (
        8625,
        "34f1d3587b8398b05de55c0ba81ed66bb925b8e75e1518dd613474d5c1ea848c",
        "100644",
        "98d3fb47e7c2337704e1f54e78adecd7c6ace728",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-qa/operator.py"): (
        5790,
        "421edfae8f4d9fda88d2d26e879573a914013652309d0a6f539ae6628e3c0739",
        "100644",
        "95391117c57dac0c867a80e4bc5d347d22e7ee41",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-qa/summary.json"): (
        1390,
        "ce838f2652b725b37bbb435055da16aaf76ae1d14a51f8eb1b62326d66e64f89",
        "100644",
        "4d2860f3257e942309a425b3211e49fe75105e93",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/whitespace-cached.json"
    ): (
        607,
        "8f79365933ab9ad7517c0423a4a519b9bc143c5c488ffc41e72a3576ec3eb8cd",
        "100644",
        "10e7987b527fc41d382c969ec544a20b96c22396",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/whitespace-cached.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/whitespace-cached.stdout.log"
    ): (
        163707,
        "79bb34fb0372fde01728de04c83543b8bc35982f0b1c8c297eec8a55d3600187",
        "100644",
        "a8cdfd8858cc70f616c7a8edbb7e565941a88c53",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/whitespace-worktree.json"
    ): (
        611,
        "3bd3fe05a75b60d24625e4f6e708af3f83e2c283729fa26935175ec217aaa630",
        "100644",
        "e58ff9a238daf28aed2dde8f09dde02543119873",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/whitespace-worktree.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/whitespace-worktree.stdout.log"
    ): (
        380093,
        "2ff8c5c5f395dda8d7a73a2189392407c4e053c3431c817e29c37a6667d88f45",
        "100644",
        "de1342dc9e8f63e24dbe7a2c59aefc4512b7a490",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/worktree-rerun.json"
    ): (
        582,
        "2b0679da17945af4f5688d33e7aaa877925cc615200976c0619a2f4f055cd4cb",
        "100644",
        "64128545f0d5d6e5a7dc6dd5aacce765d08955c5",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/worktree-rerun.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
        "-qa/worktree-rerun.stdout.log"
    ): (
        383216,
        "e63e13c3ca4cba0eab5a28784db66d706f43dd8aacb4d4af53eaacc7d1bc1015",
        "100644",
        "27739264d13cad1590086a51544d6f125da146b0",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focused-rerun/command.json"): (
        1866,
        "5068e075a8570856b7c83db7bf6868abe9d1b7c5976a6dd4fe8c0f373b33669b",
        "100644",
        "688c35f1e4f7d66d74910516eb80696d73eb33c7",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focused-rerun/operator.py"): (
        2597,
        "c611ed74840aed1958eca1d34953bdab3756fc832b1fda2c12598d22891b3876",
        "100644",
        "425e2231990da11e49935dbd362befad6a020019",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focused-rerun/pytest.xml"): (
        2585,
        "d45fd03b0d23a43beddcc095a8f3dee333a896b9f860bde0a00f606a23fb9874",
        "100644",
        "4a26ffa6458179c3e8b00eca4defe74c6817a402",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focused-rerun/stderr.log"): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focused-rerun/stdout.log"): (
        486,
        "43cd99558d15418b844ab0b7cfa8b36e20342b0cd56d4b33f5296771b52fe4e7",
        "100644",
        "c2541839431d2c7d83f1c0a02a91e56c8f1a6f8a",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-verification.json"): (
        1216,
        "bc48d2821c1c6b2f878c063f737f2da9cc3e6d17bd4bb7e94e1637666b84c60c",
        "100644",
        "646c5307fe0165e50fd8f842137126759ac1d409",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-"
        "verification.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-"
        "verification.stdout.log"
    ): (
        208993,
        "ed53cdcae50866a8d6b72be0325a27c3574ac93838f6b3ba97f9a034ffcef614",
        "100644",
        "d817ca6f5fe0057919dd21bec57d9be0d39bacd3",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.json"): (
        1239,
        "b891676e49464d275ef99201da5716eb875f4e4936515e720e5458ed38ee1bd1",
        "100644",
        "3b4ca12a40d84bcee390434a0504d53a142589e6",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.stderr.log"): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.stdout.log"): (
        44806,
        "f0af44ddfa7dc02b3beb9216b36e588de6da10454642b89b8035dc4c0b817c25",
        "100644",
        "8f986bb214e248589daec3c7fe6407bc8569b2b6",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.xml"): (
        243766,
        "5b1f368ff1b859e7bcc6eeceb729f8f1909b1d5a5ac6d82854538bc815e347ed",
        "100644",
        "328b8c6b29a72f871371ccea95a6990ba3416407",
    ),
    "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/operator.py": (
        11691,
        "1ff4ba23dba8f5960320b4314c87d613b01e504cbf76e9d7a507bea966005750",
        "100644",
        "9bdf45841b568d94b7654ca7e3fa43ec2dfa7e85",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-final.json"): (
        1023,
        "d6cc95129f0fbdc0cb11dc4bee75c675cbabe6b109a875152651a9c1393bf545",
        "100644",
        "eaacc3ba84b206b1c6bebf53d365655e942bd5ff",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-final.stderr.log"): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-final.stdout.log"): (
        291232,
        "9e946de0907f46807eb0891d4f4f4c430341431a73e0614893c38c4015afb536",
        "100644",
        "db91449aa6aeebfa4f91d80e179f8b3fdb7d00b6",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-seed.json"): (
        1035,
        "6708fd492783f37d433180eeeb0a5b1a4a853eb9a545876953b6a9fbe815b97c",
        "100644",
        "1f43278b9f2a9c775cddbf5c91eba910dfd62308",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-seed.stderr.log"): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-seed.stdout.log"): (
        283537,
        "86bf8d616686c95a8c370b2976e138b1ad06bf3f30096cd78f34d2f7c58a86b6",
        "100644",
        "4dd53fc4684adc67594b13f1a516078a19c55497",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/preservation.json"): (
        250,
        "8ba63a3c5918e198273b9cb1d55c610521d343cb902b8ba71d77e2c2b8b3119d",
        "100644",
        "d6928aeb4781f4a66b69cc973a78ee44893feb89",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/full-verification.json"
    ): (
        1064,
        "66d599899b19960b449c4eedb4c13af8de5faa41b805c1156261072304f6f438",
        "100644",
        "34e484d2ac30a37a67afa2a4801c90b42ef91266",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/full-verification.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/full-verification.stdout.log"
    ): (
        541788,
        "3383c18f9f4dbe3f1a7f78bfb336e261884b64f32b344cd6e73dc0fd6c86a6c0",
        "100644",
        "898e12a5e736abe1fde67d4dcc24f559e8c2fbf5",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-run/operator.py"): (
        3326,
        "ae913ddb7b80bf6720993e6b93a27aebe0068322d8ecd927dfcad5437d1245bc",
        "100644",
        "b5cbc43e119fff7ce7f4e088665412ffcb6c28de",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/ps51-module-probe.json"
    ): (
        696,
        "e8b52b7202fdc751ad7e36390541498756ae0636748cc78c779376390e2d5d08",
        "100644",
        "19eed5d3d0b8736d8d5cd282decd55d1d814a6e3",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/ps51-module-probe.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/ps51-module-probe.stdout.log"
    ): (
        201,
        "9237c222623dda8ac0271bffa6df009fccf41f66a28d809e29697a2696f3f333",
        "100644",
        "ef2514c8e45f304f0c7d827f466fe743bb433b3c",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-run/result.json"): (
        567,
        "681d3c6bd141bfabac2dd34f42fa2456d8dea5ee880b6b90c004416a514eaa58",
        "100644",
        "ebaf0f55bc870eff66a8a877e461aa4e82febe3e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-prefligh"
        "t.json"
    ): (
        936,
        "9752ba3a1521db818662ed323ff984344f023963084761681b1df5b807e68c2b",
        "100644",
        "05341349e4a16de7475a007eb8d54138d1d61887",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-prefligh"
        "t.log"
    ): (
        104404,
        "d7684a99de810b5dd7f71dde6e5ae0e6be345211765a649e14cb692ccfa4f629",
        "100644",
        "c6955edd1a7bca93b95548b30964f17abe59f2cd",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.json"
    ): (
        408,
        "72845693bffbbc72fd257ef03b4170f5ed6631c49a626259045be6554370fbc0",
        "100644",
        "89993555a11148e3072257cc6cd43adff8808c10",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.log"
    ): (
        20,
        "a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0",
        "100644",
        "7f6ba294132e156ccce54256b2567c8763f1b628",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.json"
    ): (
        417,
        "efda91c87bf988634e43c9413c176770dea50215c145a46b6de00da6258d2999",
        "100644",
        "3267d544aeed759de4f19806f7c2f747a60d9885",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.log"
    ): (
        29,
        "78a8ef542a70a3fcd4c2bc92f315124863264c4ee03844fffedb1855f8d19ed8",
        "100644",
        "236c74e0d8aba260aed49596b3c4a86c50c93bad",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.json"
    ): (
        421,
        "106f0e29123826c0039decda41dad007dacd6c2fe4526299a05853ffca57fcb5",
        "100644",
        "7c3079ce877900ce1e101f7db56249c1683ded04",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.log"
    ): (
        45,
        "ed645a187acaf39aa147ebc514c5c84dfaf2784e0bb6184a8d66b978a2e958f1",
        "100644",
        "1d524d85de43d3e4404d2f0c969be73125e3e069",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.json"
    ): (
        409,
        "12d75f25b3af28f9425abc12eee98ef127c8fa67544d6e3207e79be8d785a63b",
        "100644",
        "906b467835eb529d727e80d5bbe375979fae9dcb",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.log"
    ): (
        21,
        "e5e3255c328a6d2f2085c058d9866efae24527440afd3f84eb0486754f122060",
        "100644",
        "c6d872d7259439d2547db5261cd98a9e55029fd6",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.j"
        "son"
    ): (
        447,
        "1ca2bbd12e50336b375dd28ee0b8b7dc04e21017a4c621165c815cde3d11f60e",
        "100644",
        "4de767f7e0bc6d65b77f18e592ba6124a2ee2dd4",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.l"
        "og"
    ): (
        89,
        "1483b65e5ed375e4a211bd5d07ea15b8572ec1987fb279aeb59d1f43116e3819",
        "100644",
        "4b7b0d0008438cec3eb936504a072d9b234f0416",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whitespace-"
        "policy.json"
    ): (
        456,
        "33c21a1a8ac290a89075ed4b93d74fc701810689c38799932c7418bbd2ed0578",
        "100644",
        "d4615990d3a5766cf3ce214db59cef1f740957aa",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whitespace-"
        "policy.log"
    ): (
        135169,
        "a6b4a2a96a64a8e6fac066e3839fd3b592d66758144a2e962f114302e8b0008c",
        "100644",
        "109842b989bb697b0eadfc4dffa7a14e8189a16c",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy."
        "json"
    ): (
        454,
        "d6e747a3ff59ec798880bb520f440ff082c1388bd48ee80026bd46b3e5a1c359",
        "100644",
        "108c36f7556f72a257594de30f81ce1cf87a732e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy."
        "log"
    ): (
        202298,
        "4ef470f9efb1faf79f0396d88eee8478673cb27be1288e817dc93bcdfc302176",
        "100644",
        "777b78ecab26ccf00edcf19c566bb83b3a5ba5bc",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflig"
        "ht.json"
    ): (
        935,
        "60d7a7337f9daedb39efc7ed32ab7280171f2fed96c6d9aaa282adf4010334ca",
        "100644",
        "b7dd263a12eba0372242cdb3be0620ae85b51cdc",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflig"
        "ht.log"
    ): (
        104448,
        "3e0d967d1c4147d7bf5180058242d2a088fe4298f0986894ed3581dcb54aeadf",
        "100644",
        "51ecda49362754eeaee39f451da4c83bf4c890de",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/after.json"
    ): (
        102302,
        "efaa703455ddeb8cb6f2e8c0f578c7a1fd6d0b287c0129411237bbd4d62c4555",
        "100644",
        "c89c082da37a98fc5def6370466c97f8457f2500",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
        "run/run-d5866c853430445c88d95e569e725b9d/before.json"
    ): (
        102260,
        "02b4c51dce3546d4048724e1aba0e026ccd981f9294353bac15baceb475511a3",
        "100644",
        "c3eac40fa5af92ff2a15a0adbefc3fac03d9ae37",
    ),
    "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/result.json": (
        779,
        "eebb59e6440c2df3f3287067bf8d417e570f7a7315be80644cabbf4326de4486",
        "100644",
        "bb61bcfcd4bc88f95a08c9fdd399aad257603b2b",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
        "66738c261be4cc0a651c2c40107c4b0/01-Exact-candidate-preflight.log"
    ): (
        104404,
        "36680a02d6a1f0bfecfe7b99427eedb344616a212965500633ab4b05d2c300d1",
        "100644",
        "f13f170bb247fbf109fbb9d2a38a843540fa29a8",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
        "66738c261be4cc0a651c2c40107c4b0/03-Exact-candidate-postflight.log"
    ): (
        104404,
        "9b0b040deaefd005089f332f095d6d75fc5c4a8fd449d84e225ae2bcee47ba0a",
        "100644",
        "a0ee0b12fc03008b4426dce73159c8abf89ca167",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
        "66738c261be4cc0a651c2c40107c4b0/after.json"
    ): (
        102260,
        "db646e12afa012206c793ea88725eb78f3f2334854c1374b8603138169488391",
        "100644",
        "d6a6642e05c875baf3ac20048d4a7d0c8afb9d40",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
        "66738c261be4cc0a651c2c40107c4b0/before.json"
    ): (
        102260,
        "3fd10d07cd8d03dfe65f42f006ba6f4cd5b38e035848537b962d7fc75ec36a9d",
        "100644",
        "538cfa0c7c12f1af277acc8a72f1fa4a151b81d0",
    ),
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/selection.json"): (
        102680,
        "96c845479bd8ecf64f227f70a4ef5db518d76286b42d3e30f8214193abacf198",
        "100644",
        "d4b93c80652ebd2d10f47f78c3b4df4a4d92e61a",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/Native-Probe.ps1"): (
        1114,
        "64133362435cb42ed4a02a5e7feccdab35b8f2327d2475d18a267ab9899f0222",
        "100644",
        "0fe2a42b8a2da8b7bfa8b6682e8ecf17115ba5da",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/README.md"): (
        4930,
        "677c74751da5f180f0c5616b3df490a2d52ba7b2bfaa8993b2ed2360ef9ca8da",
        "100644",
        "9bc628598b6612bbb1678f46339c7ef15ba121fa",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/SHA256SUMS.txt"): (
        12171,
        "f9ae446d813d262085207e53bb95c6c426b2b46d7981734c022504d363143a5d",
        "100644",
        "8dc3e9738d1389952f6a25020159ce0d54d740cb",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/Verify-WP-PUB-01.ps1"): (
        283993,
        "965d193740d6910c7d91cc4515bb977d8fc610ef4b15a240ce7fc4397097bb16",
        "100644",
        "c78ed99964fe2bfa52eb37515fe7f7866989e97b",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/admin-admission.json"): (
        332,
        "823817228238247dfa1fc1168b2eec3a3f1ef2fb63dcc85a45a88c307cebbc54",
        "100644",
        "36c28be925bcaef7f4ad3fac13535707374ec329",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/baseline-files.json"): (
        254128,
        "dc43da8d1bcc9e980a3e85f1ba2f57ad489e8f10171e978b5eeabd21c8a07124",
        "100644",
        "15d17c5f5b27879003e41d87e154169bf77cea94",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/binding.json"): (
        165108,
        "fe6a55207bd8c7b6594f635536f0d75fd7bd7483688c58e8e50ac78288bd4776",
        "100644",
        "0af6940b1d4c5e0934a9c7de9c695a9477ddce93",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/build-provenance.json"): (
        1136,
        "7f9d61a3a71f20be248a048880a49af0ed7a9583a7627850bee3380803fff890",
        "100644",
        "14f6a25d8fc3df838cdd27d21189f5ff86edaae9",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/build_host_bundle.py"): (
        6841,
        "a5b7e555b7290d584647007b0cd76ecb0d87e4de5ab1dc3635f9e1e4631171d3",
        "100644",
        "6913d9efbc751a774486ec0bc2c98adc6c4b73de",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/Verify-WP-PUB-01.ps1"
    ): (
        284020,
        "e4a82601d893c1c7a4f92623ac96062e73053a301b00df66eb003094a6afa0b1",
        "100644",
        "16710fce3d57c08430b5c63cc31027dbfd04437f",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/bundle-r2/binding.json"
    ): (
        165119,
        "eabaa004995c42b509104686fcc60b23d0d27bc5257a56d06792b3dc7a153157",
        "100644",
        "a3856d805674fe25f4996744b9863d1df1039d55",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/build-provenance.json"
    ): (
        1136,
        "ba59cb78da2c554684e0ade8480eb339219b4b4cfdbc706ba6e177b97e82ec54",
        "100644",
        "b8d705c64d0dd9abf9c77a67331552f2f34fddbd",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/build_host_bundle.py"
    ): (
        6961,
        "407e2ae0e372a402ae9f69d5fcb00a8d9ad0fe52d33a1edabd93c9bf4d8974c5",
        "100644",
        "043f0e7b8c98e37bd8e91091672b2852fe7ff69d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/SHA256SUMS.txt"
    ): (
        2590,
        "8b486def57a6f0361580288de79282c93c3588d3b83b8931d9467ffd61c60432",
        "100644",
        "f4f7af1e52ea15046c50c98c7e190e6f554b269b",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-identity."
        "json"
    ): (
        797,
        "72d28050ff4de600aff66f089146fce1bcdc4bb61879ffae13941ba754e1135c",
        "100644",
        "01a7ca8ef10d5967107c2f7e03b7d915db87ef29",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-subject-c"
        "heck.json"
    ): (
        43,
        "362d5fc51da40ba8d0e5f5a7ea8a41b8a10c94e17990a542d96d006421bafdf8",
        "100644",
        "354d65784210bd0ece6d8ed8bc319f6bc9e43216",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/credential-access.j"
        "son"
    ): (
        174,
        "1a0644417029c0c2a1da56fd035fb9f6ff8519f574e968c86656d6784a95e7be",
        "100644",
        "14c9e02ac4ad9581b7fb7c1aaad6e51c576daa1f",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/database-safety.jso"
        "n"
    ): (
        317,
        "a3d8f98c4de724f3903a84f23fa4688a3672144f4e0ec08c594a3c6a30367410",
        "100644",
        "d083752cc6a390eb8476b04d625cadf6fb975f0d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-identity.json"
    ): (
        280,
        "0fccc5eb52b6efa41b981ae15dd60be52ef4c6a312d74c4af7e202ce68334501",
        "100644",
        "472e335cb795376ddaba84d9660c64be0cc462ab",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
        "ht.command.json"
    ): (
        3387,
        "2a5e05f1c14d8ee82f22883fdcca139e5eb4c28bd0e2af92b8ccda51de323944",
        "100644",
        "71dc2ae3e90f969668061e3229841d1f11e76862",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
        "ht.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
        "ht.stdout.bin"
    ): (
        295,
        "9d6b19c37a50008917f85626973b4e348d9256271530eb2867ef5cb18e2c90cf",
        "100644",
        "efd15fc1ece72521f07ec012c5f5fd75d6965a75",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.com"
        "mand.json"
    ): (
        1893,
        "58eb1a0dc6340488eb454f3ab2f7232da8bcb9490aef5d18604dbe7ab3c58baf",
        "100644",
        "15bedf37ce9b0036b7ccb89296ae29c2a44128f8",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.std"
        "err.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.std"
        "out.bin"
    ): (
        83,
        "47936ee1bb82f1320e426f7c91cc9f1a67b31db1b2335114d8b4c94c72182ec2",
        "100644",
        "b470e46de64d8e439ff76fe2709459451348a91e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.com"
        "mand.json"
    ): (
        1699,
        "f148bbcff381b432c85d61e6bd6410c2ead23f44e1d41c32292a3045ad8c35a2",
        "100644",
        "a9c0c1459e6673f5d70ad4e4fbe5ab8156e6998b",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.std"
        "err.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.std"
        "out.bin"
    ): (
        798,
        "dbc50e06607e603d25e99c67bf1d157361a27fbea783e1aa7ca10f4778ed116d",
        "100644",
        "ff1af994f34febbf73fc71190408f9d35edf4133",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.comm"
        "and.json"
    ): (
        1314,
        "08e9846c8b5d125c7a38694e065021a7b1668230b78f1a7324b3514939b49038",
        "100644",
        "5aee1f3f67c25c37b9e7bd7dd39f336433d2aa1d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stde"
        "rr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stdo"
        "ut.bin"
    ): (
        7,
        "c007c7e1712540ee77c9ce8e454890d905ff0193ec24907cb08ffd9d00b25d98",
        "100644",
        "89eac39afbbf78b61684dc295df326fa10b180c0",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-manifest.json"
    ): (
        310579,
        "d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5",
        "100644",
        "a4580e8a6bbd92b4a94ab12582a14cfa5ee08f2a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.com"
        "mand.json"
    ): (
        2149,
        "0761099acd7786c7d7cea1c5f6e4cd6098bae0c65111bb2538af4252a8939602",
        "100644",
        "e460cac00aea2664cc235bca9f6bf73314cf81ab",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.inv"
        "entory.json"
    ): (
        102267,
        "b6562a387836c5010917e55fff77f1e462f866d2f92a21cea43a325d85794332",
        "100644",
        "a4afd077b662208757235e33b481b3666b5dfca3",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.std"
        "err.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.std"
        "out.bin"
    ): (
        104413,
        "7cda24bdb1db79e77ce609a7ffcebbdea3df5aabc00e06aad73d0585441b0d26",
        "100644",
        "be1e9f285a286d96abe5a6d5201bb20513e07585",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/operator.py"
    ): (
        2346,
        "994635123ca97a43fbf482608989c2f51a559f7b588a786fe2f47cd16dd4af67",
        "100644",
        "b81e9db5a0b190b5534bf263de8b1d3149c99348",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/probe-result.json"
    ): (
        222,
        "2bd025f9e8ac362856e80b78ec71a25106887b01a534fbd6f50b736379abe138",
        "100644",
        "9df05f3f68505594109a734fbb2fdd4d9f9f4de3",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/tcp.json"
    ): (
        64,
        "6647c05e2f651e2b75a7a766af83b2f1e0b6333637e023c54d2e24d54a0c6632",
        "100644",
        "14c3b16d246517d3721ca17e687958d0dc3682aa",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.comm"
        "and.json"
    ): (
        1548,
        "6e622cd5fa3796d24e797b63423f474fc9f091529315290630711be6f1cfb72f",
        "100644",
        "d676efc8ba0d930b5451a0a5e46ec983a803b84a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stde"
        "rr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stdo"
        "ut.bin"
    ): (
        387,
        "b86b2d3a9947b5e7228bc8aa761d8e5da0aec24c453f223a2df2b80a8ff2b76d",
        "100644",
        "2daa9aa1391831e3e21739a4e1b0b3264e8433df",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/exact-manifest.json"
    ): (
        310579,
        "d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5",
        "100644",
        "a4580e8a6bbd92b4a94ab12582a14cfa5ee08f2a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/junit-reference.json"
    ): (
        3936,
        "e4c7d7733c55ebe5d38bcc45cfd600ae305ccba52df6f8e398153da19e08a64b",
        "100644",
        "d878db9e9afe6b243abd2c64bebbe7b5962cc7b7",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/junit_provenance.py"
    ): (
        5858,
        "aef607851f942c1337615c13a34e663f4b63d58000289a9ece50b77dd15f23ac",
        "100644",
        "ac5cb9abdc876697f6d027fb85a2deafd3967e17",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/launcher-as-generated.ps1"
    ): (
        1026,
        "bafa580dff49a29b7adbb3b05f96b86911b02a31e586fbdef9f9dea7529fadf3",
        "100644",
        "20be97b751167da064d39481a0833af6f8443cb4",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/launcher-e7e593e6b42b4f60ab5dcf7878243cfa.json"
    ): (
        255,
        "9537389292545dade4fb368a92438b379f760082a04b7680cbc121970eb4209a",
        "100644",
        "4881f2487773fee3e5d5681c944d16d33000063a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/launcher-e7e593e6b42b4f60ab5dcf7878243cfa.log"
    ): (
        2290,
        "2bf8eeb8dcf0f83a705e86a3575fbad284e739c0504b6a17f667c5852218a140",
        "100644",
        "e8b715566ae7c3576f6628def0d7d5590d501e7a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/launcher-finalization.json"
    ): (
        539,
        "cecf31dcbac23ae1689e191e436fa0168c9ee940efeb2dd5a2726f2c69447e48",
        "100644",
        "83f8c7916b9e85362ee7f93675108c3294ad6da5",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/bundle-r2/launcher.ps1"
    ): (
        1353,
        "65c4791c6d12d5b9db0a08614ad6435ee119d853926e5631b8fd4b2bb65340dd",
        "100644",
        "1c7ad6f1f93e249fa41962d2459115da66820e89",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/bundle-r2/payload.py"): (
        33524,
        "7e579134874a6821661a3fca954eebd19263b855825a4f251feee1049ceb3f01",
        "100644",
        "419ea4816d7ffc147f51430935c585ffa94304c1",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/persistence_probe.py"
    ): (
        8237,
        "9c09913976247ee6f3eb8359447e50da03d365cf088f3751a377f2ceb3373103",
        "100644",
        "4d0b2cdb35dfccab1f209decd70abeb5208b94b9",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/powershell-parser.json"
    ): (
        414,
        "6f999d8aa5f9a6efcd17d166c4e350d7a3c135947c667d9ce3742e1af69c44dc",
        "100644",
        "9d9ff6bc47f005b2b4d9e87f9e1780cd336ec1a3",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/powershell-parser.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/powershell-parser.stdout.log"
    ): (
        386,
        "14e96027682074745f162d68af7fb4bec0646f11b394aa9d54223ecd7ea5fa7c",
        "100644",
        "024a3a9c9b776ca4cad01a349568fcc94de0f2b8",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/runner_provenance.py"
    ): (
        9097,
        "41195e6722fbbd7dac11e59238a036bda9a65e65c98a0e21daa5e5fcf99aafd3",
        "100644",
        "cefbb8235d10ebb3bba2ae7ccef5dffa7a36c794",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/secret_detector.py"
    ): (
        5150,
        "49f0a52ba8df2ffe6a3a45e0944876d27f898fb1d59aceecbee8206ed48444ef",
        "100644",
        "41890b7bfa608c61c9e456c7b29eb56e32f717f1",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/SHA256SUMS.txt"
    ): (
        7959,
        "abfcb243d629c68cadd30b2c1e7c6fccc36da801f97a7df8f02cc7bfb48cb3e3",
        "100644",
        "405c45d27e30e58b173f937e984077743eabc4ca",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/after.json"
    ): (
        343428,
        "59e54c0fff7ca873f8a320e2ae5e1551ee4a0e114f335815501bbb78f81c5952",
        "100644",
        "5acc7e6c571ba5aca51bc43f8e97bd2e060e1baf",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/before.json"
    ): (
        343428,
        "59e54c0fff7ca873f8a320e2ae5e1551ee4a0e114f335815501bbb78f81c5952",
        "100644",
        "5acc7e6c571ba5aca51bc43f8e97bd2e060e1baf",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/candidate-identity.js"
        "on"
    ): (
        797,
        "72d28050ff4de600aff66f089146fce1bcdc4bb61879ffae13941ba754e1135c",
        "100644",
        "01a7ca8ef10d5967107c2f7e03b7d915db87ef29",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/candidate-subject-che"
        "ck.json"
    ): (
        43,
        "362d5fc51da40ba8d0e5f5a7ea8a41b8a10c94e17990a542d96d006421bafdf8",
        "100644",
        "354d65784210bd0ece6d8ed8bc319f6bc9e43216",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/credential-access.jso"
        "n"
    ): (
        174,
        "1a0644417029c0c2a1da56fd035fb9f6ff8519f574e968c86656d6784a95e7be",
        "100644",
        "14c9e02ac4ad9581b7fb7c1aaad6e51c576daa1f",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/database-safety.json"
    ): (
        317,
        "a3d8f98c4de724f3903a84f23fa4688a3672144f4e0ec08c594a3c6a30367410",
        "100644",
        "d083752cc6a390eb8476b04d625cadf6fb975f0d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-identity.json"
    ): (
        280,
        "0fccc5eb52b6efa41b981ae15dd60be52ef4c6a312d74c4af7e202ce68334501",
        "100644",
        "472e335cb795376ddaba84d9660c64be0cc462ab",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-readonly-preflight"
        ".command.json"
    ): (
        3387,
        "770ae83f7f7a57c76b6ef81e66000f5b25e8ac785765a8b1f1fe3b0cd05a50e2",
        "100644",
        "8dabae9a794e82fc21050e41fd447f517e58a781",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-readonly-preflight"
        ".stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-readonly-preflight"
        ".stdout.bin"
    ): (
        295,
        "9d6b19c37a50008917f85626973b4e348d9256271530eb2867ef5cb18e2c90cf",
        "100644",
        "efd15fc1ece72521f07ec012c5f5fd75d6965a75",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-target-guard.comma"
        "nd.json"
    ): (
        1893,
        "37acfc9ad31503fd358478b509fbf48797fb2034a521fe892b9e9d7da7daf81b",
        "100644",
        "7b50bb48fe7e9814c65d5a35c063960e8009ee3d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-target-guard.stder"
        "r.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-target-guard.stdou"
        "t.bin"
    ): (
        83,
        "47936ee1bb82f1320e426f7c91cc9f1a67b31db1b2335114d8b4c94c72182ec2",
        "100644",
        "b470e46de64d8e439ff76fe2709459451348a91e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-identity.comma"
        "nd.json"
    ): (
        1699,
        "89c8adc118ebe19be250b0c4078d9e04ed9e759affffed5e6afe020dc3420725",
        "100644",
        "96aeb9589b3614d88641e7b770f5295881db4d2a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-identity.stder"
        "r.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-identity.stdou"
        "t.bin"
    ): (
        798,
        "dbc50e06607e603d25e99c67bf1d157361a27fbea783e1aa7ca10f4778ed116d",
        "100644",
        "ff1af994f34febbf73fc71190408f9d35edf4133",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-version.comman"
        "d.json"
    ): (
        1314,
        "fadc390c990633857285623065542b317267314eb1edd9e41f8de212e84bf372",
        "100644",
        "c1737bed29b9c744ed3464c78e7e3c07db6d296f",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-version.stderr"
        ".bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-version.stdout"
        ".bin"
    ): (
        7,
        "c007c7e1712540ee77c9ce8e454890d905ff0193ec24907cb08ffd9d00b25d98",
        "100644",
        "89eac39afbbf78b61684dc295df326fa10b180c0",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-full.command.js"
        "on"
    ): (
        2157,
        "5b5f63b797d6b4afe1daabf1b68b0dac3e06fcc48919219f11628bddb3279975",
        "100644",
        "e0e874362dea190b2a71e2da623fabc7ed0824f3",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-full.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-full.stdout.bin"
    ): (
        544104,
        "08fbe0b740d56f820f2f93a4ee29891858418c8b32a92175d1f1a3087b2a1ccf",
        "100644",
        "1dd008bfe687e6b6647a82fa9016c926454fc4a6",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-manifest.json"
    ): (
        310579,
        "d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5",
        "100644",
        "a4580e8a6bbd92b4a94ab12582a14cfa5ee08f2a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.comma"
        "nd.json"
    ): (
        2147,
        "6fe35c3ecf2f2216031775a00dceed77f9f805880ffa9881b8387114ea577683",
        "100644",
        "dbceec552617b272256327037cabe9fc45319942",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.inven"
        "tory.json"
    ): (
        102267,
        "6159da4e1d182fd387863a2b221c1a6ce1246adde011f3521d20719565ca0b56",
        "100644",
        "973cff4dc82fa12ce06f5b780b0ba0960d29312b",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.stder"
        "r.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.stdou"
        "t.bin"
    ): (
        104413,
        "55d6c34688d7a908826b40e8e6a0a3a05c8fddf6d42e95c01148d2022e72e035",
        "100644",
        "c4880535264617e30e7b9528f966e1f2ac1ea8b6",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/full-pytest.xml"
    ): (
        185304,
        "25e7c5f89a4ea47b692009828248f630db139ba1bc2dae7b5f49bfcb494c6356",
        "100644",
        "7f005ef7030b32b0d501d8314fdbe8861b1bb2ad",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/governance.command.js"
        "on"
    ): (
        1426,
        "b2dda36b988d7c5b75444f8bec8f60280ab9a7b03222f28e0d834b2114f2919e",
        "100644",
        "138731372c5b1b7501b588a64950a8e05d6070a7",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/governance.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/governance.stdout.bin"
    ): (
        4440,
        "d088c82aed88f84631e81daa357ac42ac4220ac0542c2f0973af0d585bf3c2dd",
        "100644",
        "83a1d95a11c613f372fb8c119462e6c7afe7a12b",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/host-context.json"
    ): (
        316,
        "e86717617f2d449b2bfe3b5f0c7ce9eba9c75053a6291465117514827f60344b",
        "100644",
        "34fb545fc27ffad876f094f9b48e449f238ca3fa",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/live-subject-check.js"
        "on"
    ): (
        44,
        "36d5b3c4fce6c64adec23663691524bdd8abd133908117c673d4a029830f07ec",
        "100644",
        "79f4a9c27247811c51c8048d4c957b486685c8c1",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/operator-harness.ps1"
    ): (
        284020,
        "e4a82601d893c1c7a4f92623ac96062e73053a301b00df66eb003094a6afa0b1",
        "100644",
        "16710fce3d57c08430b5c63cc31027dbfd04437f",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/preservation.json"
    ): (
        175,
        "e96bedeea3adac3b3519eadedcc7e5d08b6fa99e813d6d0f44c860dac447112f",
        "100644",
        "38d04d21410efacee23cc11647626ac49329032e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/progress.json"
    ): (
        399,
        "f31e69165250423f7c05f5724b34dd35292d37f816cb8dd4db2cd3774d8f59cf",
        "100644",
        "7bf7ae42cdf0d7b0f392b47c87ddb7e10fb6e6dd",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-cach"
        "ed.command.json"
    ): (
        1472,
        "308443ef12e7bbd4b183f9adc4071f683bbdeeac32360482cd552269c61785a5",
        "100644",
        "31b48376afda701ad129e795207db112eaa7af38",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-cach"
        "ed.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-cach"
        "ed.stdout.bin"
    ): (
        202298,
        "4ef470f9efb1faf79f0396d88eee8478673cb27be1288e817dc93bcdfc302176",
        "100644",
        "777b78ecab26ccf00edcf19c566bb83b3a5ba5bc",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-work"
        "tree.command.json"
    ): (
        1476,
        "7ed9879e9df9da9c63bd863d3d9ef8544bd98139b7a3b6feb248451f725f9845",
        "100644",
        "24df4c96e742a2cd84b80234a8228858c72d1c5e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-work"
        "tree.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-work"
        "tree.stdout.bin"
    ): (
        135169,
        "a6b4a2a96a64a8e6fac066e3839fd3b592d66758144a2e962f114302e8b0008c",
        "100644",
        "109842b989bb697b0eadfc4dffa7a14e8189a16c",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/pytest-assessment.jso"
        "n"
    ): (
        1008,
        "370e849514fa9f9d0f268bff48d0ea0a92564b62bf6418344b14abb232f0c3e4",
        "100644",
        "949d85b281484f2c89efc4ea31e22cf8605c418d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/pytest-observation.js"
        "on"
    ): (
        424,
        "992807adb4851264bc9cf032271e326c52d59f15b7fc7b29e0c24d1132184cf6",
        "100644",
        "8725e6bfe11439a5b923dd2a3a34c6aa7f8b6abe",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/result.json"
    ): (
        687,
        "eff042bd5750be4d3422c686effc0d3c78ada9ecb2eabfb9da5a341c5bda4f89",
        "100644",
        "382febd68afb5e672ccae5a20ba4bcb0c83508e0",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/01-Exact-candidate-preflight.json"
    ): (
        936,
        "7a3132241460b0cde86c199df1f6274491e33d03c4565c681c5ed8362534a639",
        "100644",
        "43d11c8bedfb9011e7992c531f265cc717766bc1",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/01-Exact-candidate-preflight.log"
    ): (
        104448,
        "9f9376036ca8cd88f41a5aa18f217e96f78d3c227220b32a23c903b59f205b32",
        "100644",
        "c844b29fae3a60734773f2466f217efe5615278c",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/02-Ruff-lint.json"
    ): (
        408,
        "aca53d6c3d09498236a46fbaa7d313c7155806c13d4a7fa5289147381a861bbb",
        "100644",
        "0e6f42674f6c074193d982ff1911d508f67bf1b4",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/02-Ruff-lint.log"
    ): (
        20,
        "a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0",
        "100644",
        "7f6ba294132e156ccce54256b2567c8763f1b628",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/03-Ruff-format.json"
    ): (
        417,
        "901b8de88dfe3c5c1a2622ec5fda1f2e5dcbed92d08bc1fe0fe54f46f57f4c68",
        "100644",
        "774cfec77479e5bdf681c8e5982bffceaa7da68e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/03-Ruff-format.log"
    ): (
        29,
        "78a8ef542a70a3fcd4c2bc92f315124863264c4ee03844fffedb1855f8d19ed8",
        "100644",
        "236c74e0d8aba260aed49596b3c4a86c50c93bad",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/04-Mypy.json"
    ): (
        421,
        "93f7b5965945efc3ac8a0f28b6ab8b800f1c0323aaca86ec20990558bd045020",
        "100644",
        "8b9b0276e3368fc5a8198d5bdfd20cb75cea2c99",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/04-Mypy.log"
    ): (
        45,
        "ed645a187acaf39aa147ebc514c5c84dfaf2784e0bb6184a8d66b978a2e958f1",
        "100644",
        "1d524d85de43d3e4404d2f0c969be73125e3e069",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/05-Alembic-heads.json"
    ): (
        409,
        "87a6abfadf3286ab2b78905c0c72dc1ddc7c041543e5ce4b53e3155e87df8ceb",
        "100644",
        "ab7b7267ba96c24a9b5335990fa075c134264196",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/05-Alembic-heads.log"
    ): (
        21,
        "e5e3255c328a6d2f2085c058d9866efae24527440afd3f84eb0486754f122060",
        "100644",
        "c6d872d7259439d2547db5261cd98a9e55029fd6",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/06-Database-target-safety.json"
    ): (
        447,
        "5f847c00f7fd8dd07cba196c6637dda4fd2b69dfa03691577302d9e47dc9ad01",
        "100644",
        "78ec16d4419a90921603fdce26e7a176f30bbd35",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/06-Database-target-safety.log"
    ): (
        73,
        "a946ff82af55c1cc1fa6de936853c7a5031873bbbf3ceb6b19c55e738d477b92",
        "100644",
        "f4a99bcb06633b12408a5a95569c90e86eb3a974",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/07-Alembic-current.json"
    ): (
        411,
        "5e7502028c1246a8ae469d13a29a5d2be6de528f8933e3f80f6298e81d00ba60",
        "100644",
        "893bfea657018a9c03b9a313d844d852eaace7ce",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/07-Alembic-current.log"
    ): (
        151,
        "720d7dabe3e0caba431cdf8090a554148017df5884221482b9178a28674a8a7a",
        "100644",
        "f24b4eca36c941f29c1e1f84a0f04fc67ea12d32",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/09-Pytest-full-suite.json"
    ): (
        426,
        "a8cbe765d82dd6f9bfb2abd1f18cf96040e7e742dc538b3c6003e6983a74276c",
        "100644",
        "92b528edef40cea230c71c0cfb0407b8afaafd0e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/09-Pytest-full-suite.log"
    ): (
        1567,
        "db47d300e1ad99fa730bb3da46f7e4f1f9e9cecafd74256c9781d250b489e7ec",
        "100644",
        "34349e071c67a8dfcd3121acd645e579c71ca6b0",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/10-Alembic-metadata.json"
    ): (
        409,
        "b850ec07baec1a331d46118095672de7aefafd1958f370c4ad89b1d618ae2a73",
        "100644",
        "5f8548720b5606353d84a41dac20c03747606835",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/10-Alembic-metadata.log"
    ): (
        728,
        "54371131047361e3f1cc9688d8de2235fefd852c7ef4503977b8f9f878fc4f92",
        "100644",
        "16489f2f816429f9b403577cdcddeabc5259fd70",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/11-Working-tree-whitespace-policy.json"
    ): (
        456,
        "48dd3fa49b1384b7bcbef6a67e6eb9bec1350867ea8bd76c024f3d12a672869f",
        "100644",
        "2f6fdf4958c436492fd8f9fe533de7101a1c4fce",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/11-Working-tree-whitespace-policy.log"
    ): (
        135169,
        "a6b4a2a96a64a8e6fac066e3839fd3b592d66758144a2e962f114302e8b0008c",
        "100644",
        "109842b989bb697b0eadfc4dffa7a14e8189a16c",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/12-Index-whitespace-policy.json"
    ): (
        454,
        "c2dd236ef8d9bec674287caf92e800e98edd5d44dda8251a9f0eaab8766584f2",
        "100644",
        "b1ef6fe37e907b36339349055c6af5d2587e0df0",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/12-Index-whitespace-policy.log"
    ): (
        202298,
        "4ef470f9efb1faf79f0396d88eee8478673cb27be1288e817dc93bcdfc302176",
        "100644",
        "777b78ecab26ccf00edcf19c566bb83b3a5ba5bc",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/13-Exact-candidate-postflight.json"
    ): (
        935,
        "b75b74d164e8b89c5dc1963754d9b9df4c5a74c7743e1ebe8e51263c6c6bdf2e",
        "100644",
        "ad53587846b23ff3f74d088838652b0e1999ad44",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/13-Exact-candidate-postflight.log"
    ): (
        104472,
        "48a1b343e51f6f21035bbb81e6adf61297354d6d8ca4b5d2c63a718f8692853f",
        "100644",
        "4b28472387a4e65efe29df5a173da7bc85ef671a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/after.json"
    ): (
        102325,
        "dc3a78365bac1f6ee46abf684523d333f94ca33228690054e0e65926b9356bbc",
        "100644",
        "0a088003ffc56f9310940f13e9345468cff8cb8e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
        "1d063385974eadf/before.json"
    ): (
        102302,
        "3626bf579a4375292409c97f9bbbeb764cd5527776250e59ee86b66e895a8d99",
        "100644",
        "83149f9c25013aa7e67e88280f11d99206c191bd",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/selection-binding.jso"
        "n"
    ): (
        161772,
        "9de11260f8999cfec78b043ddc82a6a316feefb48d36884211ded2b136e727f8",
        "100644",
        "7b6e99636a5022aacd6a2bac3ca3b206a155ec96",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/tcp.json"
    ): (
        64,
        "6647c05e2f651e2b75a7a766af83b2f1e0b6333637e023c54d2e24d54a0c6632",
        "100644",
        "14c3b16d246517d3721ca17e687958d0dc3682aa",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/wp-persistence.comman"
        "d.json"
    ): (
        1896,
        "2e5b0b16c5a67b8a7c633b10019281de6239af39365533b45c1449cdfc7460a6",
        "100644",
        "fa69f009547c92bcea7fe6628437659b126ee5d2",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/wp-persistence.stderr"
        ".bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/wp-persistence.stdout"
        ".bin"
    ): (
        387,
        "b86b2d3a9947b5e7228bc8aa761d8e5da0aec24c453f223a2df2b80a8ff2b76d",
        "100644",
        "2daa9aa1391831e3e21739a4e1b0b3264e8433df",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "completion-assessment.json"
    ): (
        1715,
        "dd61b05aaeca459c4a772d3a3d9267cbd02052761655dc1a9b08ed6521442ac0",
        "100644",
        "2668861ae73e22c07916efbf50c72726b6f15e26",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/SHA256SUMS.txt"
    ): (
        2590,
        "2d73f456916f186207d585bed9b2c61d6c6be138cd82068f784e5543b787ce0a",
        "100644",
        "81ed8d027941e5ba488845de021f6aefd6329aac",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-identity.json"
    ): (
        797,
        "72d28050ff4de600aff66f089146fce1bcdc4bb61879ffae13941ba754e1135c",
        "100644",
        "01a7ca8ef10d5967107c2f7e03b7d915db87ef29",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-subject-check.json"
    ): (
        43,
        "362d5fc51da40ba8d0e5f5a7ea8a41b8a10c94e17990a542d96d006421bafdf8",
        "100644",
        "354d65784210bd0ece6d8ed8bc319f6bc9e43216",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/credential-access.json"
    ): (
        174,
        "1a0644417029c0c2a1da56fd035fb9f6ff8519f574e968c86656d6784a95e7be",
        "100644",
        "14c9e02ac4ad9581b7fb7c1aaad6e51c576daa1f",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/database-safety.json"
    ): (
        317,
        "a3d8f98c4de724f3903a84f23fa4688a3672144f4e0ec08c594a3c6a30367410",
        "100644",
        "d083752cc6a390eb8476b04d625cadf6fb975f0d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/db-identity.json"
    ): (
        280,
        "0fccc5eb52b6efa41b981ae15dd60be52ef4c6a312d74c4af7e202ce68334501",
        "100644",
        "472e335cb795376ddaba84d9660c64be0cc462ab",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.command"
        ".json"
    ): (
        3387,
        "7eb001d223eaa99d0492c9301b22de868ef1be7084cc87699ec992a245edb3ef",
        "100644",
        "fe0599eb58573a417319c139dbfaffbe3ae2408d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stderr."
        "bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stdout."
        "bin"
    ): (
        295,
        "9d6b19c37a50008917f85626973b4e348d9256271530eb2867ef5cb18e2c90cf",
        "100644",
        "efd15fc1ece72521f07ec012c5f5fd75d6965a75",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.command.json"
    ): (
        1893,
        "b58fc3c0e0efe8002de927b4ea0944bbbe313ab591de5546b9692b3cd16c620e",
        "100644",
        "40e433d42b49dac69ad16508582eb92c8e5b92ce",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stdout.bin"
    ): (
        83,
        "47936ee1bb82f1320e426f7c91cc9f1a67b31db1b2335114d8b4c94c72182ec2",
        "100644",
        "b470e46de64d8e439ff76fe2709459451348a91e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.command.json"
    ): (
        1699,
        "72538ba729c464f84a3602fe2feb707e29bc7676f11e687895116bfc2e0b51f9",
        "100644",
        "e9cad1a4a11dc4709d1ec96c84823ec505fc1273",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stdout.bin"
    ): (
        798,
        "dbc50e06607e603d25e99c67bf1d157361a27fbea783e1aa7ca10f4778ed116d",
        "100644",
        "ff1af994f34febbf73fc71190408f9d35edf4133",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.command.json"
    ): (
        1314,
        "12c24e2ab637dbf87a663898c13d76d1fbec50b08d9d5aa53a7777f5055c4ad2",
        "100644",
        "d671f61a012d5ce21abde2447a354a48d41e6208",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stdout.bin"
    ): (
        7,
        "c007c7e1712540ee77c9ce8e454890d905ff0193ec24907cb08ffd9d00b25d98",
        "100644",
        "89eac39afbbf78b61684dc295df326fa10b180c0",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-manifest.json"
    ): (
        310579,
        "d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5",
        "100644",
        "a4580e8a6bbd92b4a94ab12582a14cfa5ee08f2a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.command.json"
    ): (
        2138,
        "3fab8b195167c0958b3946792d159b8350886c503946be1297064c86631df60a",
        "100644",
        "5f65d479e8555e3d980e168d683481a6ff64644d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.inventory.jso"
        "n"
    ): (
        102267,
        "faf0eb3dc211810ebb5288eb1af0ed0e745259957ba5975df29e4d1d5055f3da",
        "100644",
        "f5cb7736495b4b253c8d163f2d0446c867592a4e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stdout.bin"
    ): (
        104413,
        "fc12531b8fbd8798dba33079a7dc4b3aee2859b51d147cf98ae0afd948d6a6a8",
        "100644",
        "20d939d672f7452942a4ff59c729b6e34b8a46e5",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/operator.py"
    ): (
        2293,
        "61a076c2e6121e99f4be21ecd7ad13d14d3e6ccc384c0349baca7c81088c0433",
        "100644",
        "60888ec7f8cf9a112353496ec97c4d3f31850905",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/probe-result.json"
    ): (
        327,
        "09813d213b8cc0d092593596d1d7c19589d8570fdcafa495c2bfa89b5d4c8bdd",
        "100644",
        "57f77648e78af282cf08a44ed4e51c716d253e9e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/tcp.json"
    ): (
        64,
        "6647c05e2f651e2b75a7a766af83b2f1e0b6333637e023c54d2e24d54a0c6632",
        "100644",
        "14c3b16d246517d3721ca17e687958d0dc3682aa",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.command.json"
    ): (
        1537,
        "fd8809ac70b6584a3f464073d3ccf83055218b358f1be4c42f545dc51e22c7aa",
        "100644",
        "6e46d8efecc59963e4516e7ad3442af8cb8f8b29",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stderr.bin"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stdout.bin"
    ): (
        200,
        "d18021cdbce33208bfd856f4a904c1366f6f8cd33f29ec560e1fd284daaa4fcd",
        "100644",
        "7a7a518a5371e7fc3093eee40b2a52cfeb6c5b93",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/exact-manifest.json"): (
        310579,
        "d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5",
        "100644",
        "a4580e8a6bbd92b4a94ab12582a14cfa5ee08f2a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/candidate-final.json"
    ): (
        1099,
        "736edc5810561f97f49bda59a3da9a0fc8de22b0a3bc93fd28adde560389d769",
        "100644",
        "1290a3ef416325eff2cfe168f8fb16f9384641ab",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/candidate-final.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/candidate-final.stdout.log"
    ): (
        104378,
        "c37d81c738912df867b57dea944e0f71d15759abe69f00f237611720baaad722",
        "100644",
        "d14ed7806eec1211c03073538056b5d34c5715a2",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/candidate-inventory.json"
    ): (
        102232,
        "2ec3546692191ce740c247ef4980427321f1833cf840c1fda274832ba62ce3f3",
        "100644",
        "4a67d6dda80cb73965045b8d67a503b4f75d46c5",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/governance.json"
    ): (
        444,
        "15c37c72b024e30c40adeb249850801e89e85d4eeb23373946987fb4903268c0",
        "100644",
        "764ad69a572c8e1c7cefe428f3844148844dd55a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/governance.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/governance.stdout.log"
    ): (
        8625,
        "34f1d3587b8398b05de55c0ba81ed66bb925b8e75e1518dd613474d5c1ea848c",
        "100644",
        "98d3fb47e7c2337704e1f54e78adecd7c6ace728",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/final-qa/operator.py"): (
        7515,
        "24cd886469a4333dc60651308387285fe899f6873d24f5339e8cb59a1481532e",
        "100644",
        "739853ac5b72fee63bdd94049f54d7d41934ef77",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/whitespace-cached.json"
    ): (
        464,
        "477d36c87bbe92232a5b8c7060592ef2bd2215e6ec590f647ae431df160f8f6c",
        "100644",
        "ecfa777a58781b1458566357a90073ba00eca05e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/whitespace-cached.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/whitespace-cached.stdout.log"
    ): (
        164177,
        "298ed0f999e3b6f185f516502bb370e2100a8798e98df7c1932318fdc404ae01",
        "100644",
        "fa59e06bb11e13583a38adb3634ffac2011ea572",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/whitespace-worktree.json"
    ): (
        466,
        "910d87ea1188365591a0bca630017265b191b04d9e6f2cc378428984399b96f2",
        "100644",
        "fe36bbfeecf3f6de166112f8acc4c165ed5f2d3d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/whitespace-worktree.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "final-qa/whitespace-worktree.stdout.log"
    ): (
        407003,
        "c005ccb8b4977775fdb93928ec5216ea7bfcb2f91cb533e8fb08aa319e32a4e3",
        "100644",
        "efd491d222c6f80d1f083574df8d5cf5bb548ced",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/junit-reference.json"): (
        3936,
        "e4c7d7733c55ebe5d38bcc45cfd600ae305ccba52df6f8e398153da19e08a64b",
        "100644",
        "d878db9e9afe6b243abd2c64bebbe7b5962cc7b7",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/junit_provenance.py"): (
        5858,
        "aef607851f942c1337615c13a34e663f4b63d58000289a9ece50b77dd15f23ac",
        "100644",
        "ac5cb9abdc876697f6d027fb85a2deafd3967e17",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/launcher.ps1"): (
        986,
        "53e642e18f98f3f566d6c6286c6a9831bbd71025be794c3f02af1b705ad0141a",
        "100644",
        "3e17ec827432390472bb515fe443fb178d5eee8a",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/payload.py"): (
        33524,
        "7e579134874a6821661a3fca954eebd19263b855825a4f251feee1049ceb3f01",
        "100644",
        "419ea4816d7ffc147f51430935c585ffa94304c1",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/persistence_probe.py"): (
        7343,
        "471a30fd968039c7e1d6345c96ad0282583e8d0eab6fba1eabbdca2bbda4bbb0",
        "100644",
        "0aae12691a98eb0b2c563ab94d507a97f08fbb0f",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/runner_provenance.py"): (
        9097,
        "41195e6722fbbd7dac11e59238a036bda9a65e65c98a0e21daa5e5fcf99aafd3",
        "100644",
        "cefbb8235d10ebb3bba2ae7ccef5dffa7a36c794",
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/secret_detector.py"): (
        5150,
        "49f0a52ba8df2ffe6a3a45e0944876d27f898fb1d59aceecbee8206ed48444ef",
        "100644",
        "41890b7bfa608c61c9e456c7b29eb56e32f717f1",
    ),
    ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/README.md"): (
        5145,
        "752f5261fd9eb8b85aba5a3e7ae232a20d5971d7e3c93b70087139119a1492d2",
        "100644",
        "82ad478c99a23de97334f48298d293a54dcd1255",
    ),
    ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/SHA256SUMS.txt"): (
        2215,
        "6da446c40ed508a37bf6ae6e60d64375a2843a695246a94ce84e9b3a06e70eb7",
        "100644",
        "9d4298661e546622d789ffb6a275e7191486445a",
    ),
    ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/baseline-files.json"): (
        292490,
        "1932cc2a659181f9c89d9cede27c8ca7f3420da9a58f64f6fe6bd15ac6927933",
        "100644",
        "85d527346cda1df6bdcbd69d0bc22fa9836d1b3c",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/completion-assessment.json"
    ): (
        2145,
        "42e25aa2a3632b0d691936e72b956d175c7395505802d4dee3a1c187ddd50d6a",
        "100644",
        "ad5af758f7cc55a9a16dfdd8f9bdde0a24cea2ff",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/candidate-final.json"
    ): (
        1100,
        "60a5949192c553d18b5d3e07bd052a94108da87d9a143b358f3b112c71648091",
        "100644",
        "0b9ba242a06a21e76285ba6a27170e36dfd3b11a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/candidate-final.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/candidate-final.stdout.log"
    ): (
        104403,
        "b1f0ccae48c9b9de370a4ee29d0e62dc04871c7378e229c1a246bd507d959ca5",
        "100644",
        "7f4d04c1ccf272697cb216b9752196f2c29346d7",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/candidate-inventory.json"
    ): (
        102256,
        "2931c754f58f0aa675dd30043cf112ce956434f654b103a9dfd4b2b8ef224c8b",
        "100644",
        "cdfd053267ad261389e885e1ac9fd4e9e00c39e7",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/governance.json"
    ): (
        444,
        "15c37c72b024e30c40adeb249850801e89e85d4eeb23373946987fb4903268c0",
        "100644",
        "764ad69a572c8e1c7cefe428f3844148844dd55a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/governance.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/governance.stdout.log"
    ): (
        8625,
        "34f1d3587b8398b05de55c0ba81ed66bb925b8e75e1518dd613474d5c1ea848c",
        "100644",
        "98d3fb47e7c2337704e1f54e78adecd7c6ace728",
    ),
    ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/final-qa/operator.py"): (
        7746,
        "071b631d05b8465076a624e4b812c3fb213c41f179ddbb2c311ec39e7c66abc6",
        "100644",
        "84b749f3431952d0504fee122c65f29380ba184d",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/whitespace-cached.json"
    ): (
        464,
        "b1c309de1df43a1541f83b2b348f374cf3235f41b1e9753ebf5a2b7b8a3fd2e9",
        "100644",
        "056ce69b4adf98febffc7b1729aca78ee935e8bc",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/whitespace-cached.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/whitespace-cached.stdout.log"
    ): (
        164690,
        "b26bd86b2eec2036845a1447467cd5c66bb238a912ad49fd3ab1ecaca7bdb9a4",
        "100644",
        "94f04ebf865d7037076cc5b7d32709e4a8c16378",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/whitespace-worktree.json"
    ): (
        466,
        "a6455ce4b5c8b4548ade81ce0ca988bbd8f63429ff88c23e1b657c041f97e6b0",
        "100644",
        "afafc81c24893dfe6b039ff93ffd35ab10b2a29b",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/whitespace-worktree.stderr.log"
    ): (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "100644",
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/final-qa/whitespace-worktree.stdout.log"
    ): (
        435745,
        "acc6875e88b73ec9bc0e40a5c68da5624694027fac1e57108bf8689f0284bd96",
        "100644",
        "0debc311ed250525203232a637035280f64eaf28",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/source-db-identity.json"
    ): (
        280,
        "0fccc5eb52b6efa41b981ae15dd60be52ef4c6a312d74c4af7e202ce68334501",
        "100644",
        "472e335cb795376ddaba84d9660c64be0cc462ab",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/source-exact-manifest.json"
    ): (
        310579,
        "d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5",
        "100644",
        "a4580e8a6bbd92b4a94ab12582a14cfa5ee08f2a",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/source-preservation.json"
    ): (
        175,
        "e96bedeea3adac3b3519eadedcc7e5d08b6fa99e813d6d0f44c860dac447112f",
        "100644",
        "38d04d21410efacee23cc11647626ac49329032e",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/source-pytest-assessment.json"
    ): (
        1008,
        "370e849514fa9f9d0f268bff48d0ea0a92564b62bf6418344b14abb232f0c3e4",
        "100644",
        "949d85b281484f2c89efc4ea31e22cf8605c418d",
    ),
    ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/source-result.json"): (
        687,
        "eff042bd5750be4d3422c686effc0d3c78ada9ecb2eabfb9da5a341c5bda4f89",
        "100644",
        "382febd68afb5e672ccae5a20ba4bcb0c83508e0",
    ),
    (
        "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
        "/verification-summary.json"
    ): (
        1304,
        "cf39993be484035d430b95c1653dc0983f3e2a1a9805d2512be9dd1f96d91d1b",
        "100644",
        "a4d6dffbaaa997fe6e6778642d37e2e9dccb4252",
    ),
}
AFFECTED: frozenset[str] = frozenset(
    (
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/SHA256SUMS.txt"),
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/after.json",
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/before.json",
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/candidate.json"),
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/commands.json",
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/compl"
            "etion-assessment.json"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/db-admission.json"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/docker-probe.json"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-preflight.json"),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-preflight.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/exact-postfocused.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/exact-postfocused.stdout.log"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-qa/governance.json"),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/governance.stdout.log"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-qa/summary.json"),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/whitespace-cached.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/whitespace-cached.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/whitespace-worktree.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/whitespace-worktree.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/worktree-rerun.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
            "-qa/worktree-rerun.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focus"
            "ed-rerun/command.json"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focused-rerun/stdout.log"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-verification.json"),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-"
            "verification.stdout.log"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.json"),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offli"
            "ne-pytest.stdout.log"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.xml"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-final.json"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-final.stdout.log"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-seed.json"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-seed.stdout.log"),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/preservation.json"),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/full-verification.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/full-verification.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/ps51-module-probe.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/ps51-module-probe.stdout.log"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-run/result.json"),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-prefligh"
            "t.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-prefligh"
            "t.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.j"
            "son"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.l"
            "og"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whitespace-"
            "policy.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whitespace-"
            "policy.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy."
            "json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy."
            "log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflig"
            "ht.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
            "run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflig"
            "ht.log"
        ),
        "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/result.json",
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
            "66738c261be4cc0a651c2c40107c4b0/01-Exact-candidate-preflight.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
            "66738c261be4cc0a651c2c40107c4b0/03-Exact-candidate-postflight.log"
        ),
        ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/selection.json"),
        ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/SHA256SUMS.txt"),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "Verify-WP-PUB-01.ps1"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "admin-admission.json"
        ),
        ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/baseline-files.json"),
        ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/binding.json"),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "build-provenance.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/Verify-WP-PUB-01.ps1"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/binding.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/build-provenance.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/build_host_bundle.py"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/SHA256SUMS.txt"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
            "ht.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.std"
            "out.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.std"
            "out.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/operator.py"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stdo"
            "ut.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/launcher-as-generated.ps1"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/launcher-e7e593e6b42b4f60ab5dcf7878243cfa.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/launcher-finalization.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/launcher.ps1"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/persistence_probe.py"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/powershell-parser.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/powershell-parser.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/SHA256SUMS.txt"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-readonly-preflight"
            ".stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-target-guard.stdou"
            "t.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-full.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.stdou"
            "t.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/governance.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/operator-harness.ps1"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-cach"
            "ed.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-work"
            "tree.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/01-Exact-candidate-preflight.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/01-Exact-candidate-preflight.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/02-Ruff-lint.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/02-Ruff-lint.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/03-Ruff-format.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/03-Ruff-format.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/04-Mypy.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/04-Mypy.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/05-Alembic-heads.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/05-Alembic-heads.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/06-Database-target-safety.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/06-Database-target-safety.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/07-Alembic-current.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/07-Alembic-current.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/09-Pytest-full-suite.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/09-Pytest-full-suite.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/10-Alembic-metadata.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/10-Alembic-metadata.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/11-Working-tree-whitespace-policy.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/11-Working-tree-whitespace-policy.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/12-Index-whitespace-policy.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/12-Index-whitespace-policy.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/13-Exact-candidate-postflight.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
            "1d063385974eadf/13-Exact-candidate-postflight.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "bundle-r2/verify-20261026T073348Z-7d8002e8a744/wp-persistence.stdout"
            ".bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "completion-assessment.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "db-probe-20261026T071558Z-4f69f3cb5cb0/SHA256SUMS.txt"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stdout."
            "bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stdout.bin"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/candidate-final.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/candidate-final.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/governance.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/governance.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/whitespace-cached.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/whitespace-cached.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/whitespace-worktree.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
            "final-qa/whitespace-worktree.stdout.log"
        ),
        ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/launcher.ps1"),
        ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/SHA256SUMS.txt"),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/baseline-files.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/completion-assessment.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/candidate-final.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/candidate-final.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/governance.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/governance.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/whitespace-cached.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/whitespace-cached.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/whitespace-worktree.json"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/final-qa/whitespace-worktree.stdout.log"
        ),
        (
            "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
            "/verification-summary.json"
        ),
    )
)
CHECKSUM_ROWS: dict[str, tuple[tuple[str, str], ...]] = {
    ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/SHA256SUMS.txt"): (
        (
            "after.json",
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/after.json",
        ),
        (
            "before.json",
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/before.json",
        ),
        (
            "candidate.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/candidate.json"),
        ),
        (
            "commands.json",
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/commands.json",
        ),
        (
            "completion-assessment.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/compl"
                "etion-assessment.json"
            ),
        ),
        (
            "db-admission.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/db-admission.json"),
        ),
        (
            "docker-probe.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/docker-probe.json"),
        ),
        (
            "docker-probe.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/docke"
                "r-probe.stderr.log"
            ),
        ),
        (
            "docker-probe.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/docke"
                "r-probe.stdout.log"
            ),
        ),
        (
            "exact-manifest.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/exact-manifest.json"),
        ),
        (
            "final-inventory.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-inventory.json"),
        ),
        (
            "final-preflight.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-preflight.json"),
        ),
        (
            "final-preflight.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-preflight.stderr.log"
            ),
        ),
        (
            "final-preflight.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-preflight.stdout.log"
            ),
        ),
        (
            "final-qa/exact-inventory.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/exact-inventory.json"
            ),
        ),
        (
            "final-qa/exact-postfocused.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/exact-postfocused.json"
            ),
        ),
        (
            "final-qa/exact-postfocused.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/exact-postfocused.stderr.log"
            ),
        ),
        (
            "final-qa/exact-postfocused.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/exact-postfocused.stdout.log"
            ),
        ),
        (
            "final-qa/governance.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/governance.json"
            ),
        ),
        (
            "final-qa/governance.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/governance.stderr.log"
            ),
        ),
        (
            "final-qa/governance.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/governance.stdout.log"
            ),
        ),
        (
            "final-qa/operator.py",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final-qa/operator.py"),
        ),
        (
            "final-qa/summary.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/summary.json"
            ),
        ),
        (
            "final-qa/whitespace-cached.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/whitespace-cached.json"
            ),
        ),
        (
            "final-qa/whitespace-cached.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/whitespace-cached.stderr.log"
            ),
        ),
        (
            "final-qa/whitespace-cached.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/whitespace-cached.stdout.log"
            ),
        ),
        (
            "final-qa/whitespace-worktree.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/whitespace-worktree.json"
            ),
        ),
        (
            "final-qa/whitespace-worktree.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/whitespace-worktree.stderr.log"
            ),
        ),
        (
            "final-qa/whitespace-worktree.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/whitespace-worktree.stdout.log"
            ),
        ),
        (
            "final-qa/worktree-rerun.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/worktree-rerun.json"
            ),
        ),
        (
            "final-qa/worktree-rerun.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/worktree-rerun.stderr.log"
            ),
        ),
        (
            "final-qa/worktree-rerun.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/final"
                "-qa/worktree-rerun.stdout.log"
            ),
        ),
        (
            "focused-rerun/command.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focus"
                "ed-rerun/command.json"
            ),
        ),
        (
            "focused-rerun/operator.py",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focus"
                "ed-rerun/operator.py"
            ),
        ),
        (
            "focused-rerun/pytest.xml",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focus"
                "ed-rerun/pytest.xml"
            ),
        ),
        (
            "focused-rerun/stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focus"
                "ed-rerun/stderr.log"
            ),
        ),
        (
            "focused-rerun/stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/focus"
                "ed-rerun/stdout.log"
            ),
        ),
        (
            "full-verification.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-"
                "verification.json"
            ),
        ),
        (
            "full-verification.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-"
                "verification.stderr.log"
            ),
        ),
        (
            "full-verification.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/full-"
                "verification.stdout.log"
            ),
        ),
        (
            "offline-pytest.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.json"),
        ),
        (
            "offline-pytest.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offli"
                "ne-pytest.stderr.log"
            ),
        ),
        (
            "offline-pytest.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offli"
                "ne-pytest.stdout.log"
            ),
        ),
        (
            "offline-pytest.xml",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/offline-pytest.xml"),
        ),
        (
            "operator.py",
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/operator.py",
        ),
        (
            "prepare-final.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-final.json"),
        ),
        (
            "prepare-final.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepa"
                "re-final.stderr.log"
            ),
        ),
        (
            "prepare-final.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepa"
                "re-final.stdout.log"
            ),
        ),
        (
            "prepare-seed.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepare-seed.json"),
        ),
        (
            "prepare-seed.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepa"
                "re-seed.stderr.log"
            ),
        ),
        (
            "prepare-seed.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/prepa"
                "re-seed.stdout.log"
            ),
        ),
        (
            "preservation.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/preservation.json"),
        ),
        (
            "ps51-run/full-verification.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/full-verification.json"
            ),
        ),
        (
            "ps51-run/full-verification.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/full-verification.stderr.log"
            ),
        ),
        (
            "ps51-run/full-verification.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/full-verification.stdout.log"
            ),
        ),
        (
            "ps51-run/operator.py",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-run/operator.py"),
        ),
        (
            "ps51-run/ps51-module-probe.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/ps51-module-probe.json"
            ),
        ),
        (
            "ps51-run/ps51-module-probe.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/ps51-module-probe.stderr.log"
            ),
        ),
        (
            "ps51-run/ps51-module-probe.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/ps51-module-probe.stdout.log"
            ),
        ),
        (
            "ps51-run/result.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-run/result.json"),
        ),
        (
            ("ps51-run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-preflight.json"),
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-prefligh"
                "t.json"
            ),
        ),
        (
            ("ps51-run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-preflight.log"),
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-prefligh"
                "t.log"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.json"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/02-Ruff-lint.log"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.json"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/03-Ruff-format.log"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.json"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/04-Mypy.log"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.json"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/05-Alembic-heads.log"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.j"
                "son"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/06-Database-target-safety.l"
                "og"
            ),
        ),
        (
            (
                "ps51-run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whites"
                "pace-policy.json"
            ),
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whitespace-"
                "policy.json"
            ),
        ),
        (
            ("ps51-run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whitespace-policy.log"),
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/11-Working-tree-whitespace-"
                "policy.log"
            ),
        ),
        (
            ("ps51-run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy.json"),
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy."
                "json"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/12-Index-whitespace-policy."
                "log"
            ),
        ),
        (
            ("ps51-run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflight.json"),
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflig"
                "ht.json"
            ),
        ),
        (
            ("ps51-run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflight.log"),
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/13-Exact-candidate-postflig"
                "ht.log"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/after.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/after.json"
            ),
        ),
        (
            "ps51-run/run-d5866c853430445c88d95e569e725b9d/before.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/ps51-"
                "run/run-d5866c853430445c88d95e569e725b9d/before.json"
            ),
        ),
        (
            "README.md",
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/README.md",
        ),
        (
            "result.json",
            "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/result.json",
        ),
        (
            "run-b66738c261be4cc0a651c2c40107c4b0/01-Exact-candidate-preflight.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
                "66738c261be4cc0a651c2c40107c4b0/01-Exact-candidate-preflight.log"
            ),
        ),
        (
            "run-b66738c261be4cc0a651c2c40107c4b0/03-Exact-candidate-postflight.log",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
                "66738c261be4cc0a651c2c40107c4b0/03-Exact-candidate-postflight.log"
            ),
        ),
        (
            "run-b66738c261be4cc0a651c2c40107c4b0/after.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
                "66738c261be4cc0a651c2c40107c4b0/after.json"
            ),
        ),
        (
            "run-b66738c261be4cc0a651c2c40107c4b0/before.json",
            (
                "docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/run-b"
                "66738c261be4cc0a651c2c40107c4b0/before.json"
            ),
        ),
        (
            "selection.json",
            ("docs/verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/selection.json"),
        ),
    ),
    ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/SHA256SUMS.txt"): (
        (
            "admin-admission.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "admin-admission.json"
            ),
        ),
        (
            "baseline-files.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "baseline-files.json"
            ),
        ),
        (
            "binding.json",
            ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/binding.json"),
        ),
        (
            "build-provenance.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "build-provenance.json"
            ),
        ),
        (
            "build_host_bundle.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "build_host_bundle.py"
            ),
        ),
        (
            "bundle-r2/binding.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/binding.json"
            ),
        ),
        (
            "bundle-r2/build-provenance.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/build-provenance.json"
            ),
        ),
        (
            "bundle-r2/build_host_bundle.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/build_host_bundle.py"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-identity."
                "json"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-subject-check.json"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-subject-c"
                "heck.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/credential-access.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/credential-access.j"
                "son"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/database-safety.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/database-safety.jso"
                "n"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-identity.json"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflight.command.json"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
                "ht.command.json"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflight.stderr.bin"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
                "ht.stderr.bin"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflight.stdout.bin"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
                "ht.stdout.bin"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.command.json"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.com"
                "mand.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.std"
                "err.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.std"
                "out.bin"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.command.json"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.com"
                "mand.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.std"
                "err.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.std"
                "out.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.comm"
                "and.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stde"
                "rr.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stdo"
                "ut.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-manifest.json"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.command.json"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.com"
                "mand.json"
            ),
        ),
        (
            ("bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.inventory.json"),
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.inv"
                "entory.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.std"
                "err.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.std"
                "out.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/operator.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/operator.py"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/probe-result.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/probe-result.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/tcp.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/tcp.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.comm"
                "and.json"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stde"
                "rr.bin"
            ),
        ),
        (
            "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stdo"
                "ut.bin"
            ),
        ),
        (
            "bundle-r2/exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/exact-manifest.json"
            ),
        ),
        (
            "bundle-r2/junit-reference.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/junit-reference.json"
            ),
        ),
        (
            "bundle-r2/junit_provenance.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/junit_provenance.py"
            ),
        ),
        (
            "bundle-r2/launcher-as-generated.ps1",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/launcher-as-generated.ps1"
            ),
        ),
        (
            "bundle-r2/launcher-finalization.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/launcher-finalization.json"
            ),
        ),
        (
            "bundle-r2/launcher.ps1",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/launcher.ps1"
            ),
        ),
        (
            "bundle-r2/payload.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/payload.py"
            ),
        ),
        (
            "bundle-r2/persistence_probe.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/persistence_probe.py"
            ),
        ),
        (
            "bundle-r2/powershell-parser.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/powershell-parser.json"
            ),
        ),
        (
            "bundle-r2/powershell-parser.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/powershell-parser.stderr.log"
            ),
        ),
        (
            "bundle-r2/powershell-parser.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/powershell-parser.stdout.log"
            ),
        ),
        (
            "bundle-r2/runner_provenance.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/runner_provenance.py"
            ),
        ),
        (
            "bundle-r2/secret_detector.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/secret_detector.py"
            ),
        ),
        (
            "bundle-r2/Verify-WP-PUB-01.ps1",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/Verify-WP-PUB-01.ps1"
            ),
        ),
        (
            "completion-assessment.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "completion-assessment.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-identity.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-subject-check.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-subject-check.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/credential-access.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/credential-access.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/database-safety.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/database-safety.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-identity.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.command"
                ".json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stderr."
                "bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stdout."
                "bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.command.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stderr.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stdout.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.command.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stderr.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stdout.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.command.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stderr.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stdout.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-manifest.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.command.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.inventory.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.inventory.jso"
                "n"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stderr.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stdout.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/operator.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/operator.py"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/probe-result.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/probe-result.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/tcp.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/tcp.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.command.json"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stderr.bin"
            ),
        ),
        (
            "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stdout.bin"
            ),
        ),
        (
            "exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "exact-manifest.json"
            ),
        ),
        (
            "final-qa/candidate-final.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/candidate-final.json"
            ),
        ),
        (
            "final-qa/candidate-final.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/candidate-final.stderr.log"
            ),
        ),
        (
            "final-qa/candidate-final.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/candidate-final.stdout.log"
            ),
        ),
        (
            "final-qa/candidate-inventory.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/candidate-inventory.json"
            ),
        ),
        (
            "final-qa/governance.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/governance.json"
            ),
        ),
        (
            "final-qa/governance.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/governance.stderr.log"
            ),
        ),
        (
            "final-qa/governance.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/governance.stdout.log"
            ),
        ),
        (
            "final-qa/operator.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/operator.py"
            ),
        ),
        (
            "final-qa/whitespace-cached.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/whitespace-cached.json"
            ),
        ),
        (
            "final-qa/whitespace-cached.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/whitespace-cached.stderr.log"
            ),
        ),
        (
            "final-qa/whitespace-cached.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/whitespace-cached.stdout.log"
            ),
        ),
        (
            "final-qa/whitespace-worktree.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/whitespace-worktree.json"
            ),
        ),
        (
            "final-qa/whitespace-worktree.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/whitespace-worktree.stderr.log"
            ),
        ),
        (
            "final-qa/whitespace-worktree.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "final-qa/whitespace-worktree.stdout.log"
            ),
        ),
        (
            "junit-reference.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "junit-reference.json"
            ),
        ),
        (
            "junit_provenance.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "junit_provenance.py"
            ),
        ),
        (
            "launcher.ps1",
            ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/launcher.ps1"),
        ),
        (
            "Native-Probe.ps1",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "Native-Probe.ps1"
            ),
        ),
        (
            "payload.py",
            ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/payload.py"),
        ),
        (
            "persistence_probe.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "persistence_probe.py"
            ),
        ),
        (
            "README.md",
            ("docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/README.md"),
        ),
        (
            "runner_provenance.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "runner_provenance.py"
            ),
        ),
        (
            "secret_detector.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "secret_detector.py"
            ),
        ),
        (
            "Verify-WP-PUB-01.ps1",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "Verify-WP-PUB-01.ps1"
            ),
        ),
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/SHA256SUMS.txt"
    ): (
        (
            "candidate-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-identity."
                "json"
            ),
        ),
        (
            "candidate-subject-check.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/candidate-subject-c"
                "heck.json"
            ),
        ),
        (
            "credential-access.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/credential-access.j"
                "son"
            ),
        ),
        (
            "database-safety.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/database-safety.jso"
                "n"
            ),
        ),
        (
            "db-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-identity.json"
            ),
        ),
        (
            "db-readonly-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
                "ht.command.json"
            ),
        ),
        (
            "db-readonly-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
                "ht.stderr.bin"
            ),
        ),
        (
            "db-readonly-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-readonly-preflig"
                "ht.stdout.bin"
            ),
        ),
        (
            "db-target-guard.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.com"
                "mand.json"
            ),
        ),
        (
            "db-target-guard.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.std"
                "err.bin"
            ),
        ),
        (
            "db-target-guard.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/db-target-guard.std"
                "out.bin"
            ),
        ),
        (
            "docker-identity.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.com"
                "mand.json"
            ),
        ),
        (
            "docker-identity.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.std"
                "err.bin"
            ),
        ),
        (
            "docker-identity.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-identity.std"
                "out.bin"
            ),
        ),
        (
            "docker-version.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.comm"
                "and.json"
            ),
        ),
        (
            "docker-version.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stde"
                "rr.bin"
            ),
        ),
        (
            "docker-version.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/docker-version.stdo"
                "ut.bin"
            ),
        ),
        (
            "exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-manifest.json"
            ),
        ),
        (
            "exact-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.com"
                "mand.json"
            ),
        ),
        (
            "exact-preflight.inventory.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.inv"
                "entory.json"
            ),
        ),
        (
            "exact-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.std"
                "err.bin"
            ),
        ),
        (
            "exact-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/exact-preflight.std"
                "out.bin"
            ),
        ),
        (
            "operator.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/operator.py"
            ),
        ),
        (
            "probe-result.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/probe-result.json"
            ),
        ),
        (
            "tcp.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/tcp.json"
            ),
        ),
        (
            "wp-persistence.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.comm"
                "and.json"
            ),
        ),
        (
            "wp-persistence.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stde"
                "rr.bin"
            ),
        ),
        (
            "wp-persistence.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/db-probe-20261026T071850Z-37551d9f14b3/wp-persistence.stdo"
                "ut.bin"
            ),
        ),
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "bundle-r2/verify-20261026T073348Z-7d8002e8a744/SHA256SUMS.txt"
    ): (
        (
            "after.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/after.json"
            ),
        ),
        (
            "before.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/before.json"
            ),
        ),
        (
            "candidate-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/candidate-identity.js"
                "on"
            ),
        ),
        (
            "candidate-subject-check.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/candidate-subject-che"
                "ck.json"
            ),
        ),
        (
            "credential-access.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/credential-access.jso"
                "n"
            ),
        ),
        (
            "database-safety.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/database-safety.json"
            ),
        ),
        (
            "db-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-identity.json"
            ),
        ),
        (
            "db-readonly-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-readonly-preflight"
                ".command.json"
            ),
        ),
        (
            "db-readonly-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-readonly-preflight"
                ".stderr.bin"
            ),
        ),
        (
            "db-readonly-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-readonly-preflight"
                ".stdout.bin"
            ),
        ),
        (
            "db-target-guard.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-target-guard.comma"
                "nd.json"
            ),
        ),
        (
            "db-target-guard.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-target-guard.stder"
                "r.bin"
            ),
        ),
        (
            "db-target-guard.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/db-target-guard.stdou"
                "t.bin"
            ),
        ),
        (
            "docker-identity.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-identity.comma"
                "nd.json"
            ),
        ),
        (
            "docker-identity.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-identity.stder"
                "r.bin"
            ),
        ),
        (
            "docker-identity.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-identity.stdou"
                "t.bin"
            ),
        ),
        (
            "docker-version.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-version.comman"
                "d.json"
            ),
        ),
        (
            "docker-version.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-version.stderr"
                ".bin"
            ),
        ),
        (
            "docker-version.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/docker-version.stdout"
                ".bin"
            ),
        ),
        (
            "exact-full.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-full.command.js"
                "on"
            ),
        ),
        (
            "exact-full.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-full.stderr.bin"
            ),
        ),
        (
            "exact-full.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-full.stdout.bin"
            ),
        ),
        (
            "exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-manifest.json"
            ),
        ),
        (
            "exact-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.comma"
                "nd.json"
            ),
        ),
        (
            "exact-preflight.inventory.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.inven"
                "tory.json"
            ),
        ),
        (
            "exact-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.stder"
                "r.bin"
            ),
        ),
        (
            "exact-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/exact-preflight.stdou"
                "t.bin"
            ),
        ),
        (
            "full-pytest.xml",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/full-pytest.xml"
            ),
        ),
        (
            "governance.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/governance.command.js"
                "on"
            ),
        ),
        (
            "governance.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/governance.stderr.bin"
            ),
        ),
        (
            "governance.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/governance.stdout.bin"
            ),
        ),
        (
            "host-context.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/host-context.json"
            ),
        ),
        (
            "live-subject-check.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/live-subject-check.js"
                "on"
            ),
        ),
        (
            "operator-harness.ps1",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/operator-harness.ps1"
            ),
        ),
        (
            "preservation.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/preservation.json"
            ),
        ),
        (
            "progress.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/progress.json"
            ),
        ),
        (
            "public-reference-cached.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-cach"
                "ed.command.json"
            ),
        ),
        (
            "public-reference-cached.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-cach"
                "ed.stderr.bin"
            ),
        ),
        (
            "public-reference-cached.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-cach"
                "ed.stdout.bin"
            ),
        ),
        (
            "public-reference-worktree.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-work"
                "tree.command.json"
            ),
        ),
        (
            "public-reference-worktree.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-work"
                "tree.stderr.bin"
            ),
        ),
        (
            "public-reference-worktree.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/public-reference-work"
                "tree.stdout.bin"
            ),
        ),
        (
            "pytest-assessment.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/pytest-assessment.jso"
                "n"
            ),
        ),
        (
            "pytest-observation.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/pytest-observation.js"
                "on"
            ),
        ),
        (
            "result.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/result.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/01-Exact-candidate-preflight.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/01-Exact-candidate-preflight.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/01-Exact-candidate-preflight.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/01-Exact-candidate-preflight.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/02-Ruff-lint.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/02-Ruff-lint.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/02-Ruff-lint.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/02-Ruff-lint.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/03-Ruff-format.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/03-Ruff-format.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/03-Ruff-format.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/03-Ruff-format.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/04-Mypy.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/04-Mypy.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/04-Mypy.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/04-Mypy.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/05-Alembic-heads.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/05-Alembic-heads.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/05-Alembic-heads.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/05-Alembic-heads.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/06-Database-target-safety.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/06-Database-target-safety.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/06-Database-target-safety.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/06-Database-target-safety.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/07-Alembic-current.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/07-Alembic-current.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/07-Alembic-current.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/07-Alembic-current.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/09-Pytest-full-suite.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/09-Pytest-full-suite.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/09-Pytest-full-suite.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/09-Pytest-full-suite.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/10-Alembic-metadata.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/10-Alembic-metadata.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/10-Alembic-metadata.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/10-Alembic-metadata.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/11-Working-tree-whitespace-policy.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/11-Working-tree-whitespace-policy.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/11-Working-tree-whitespace-policy.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/11-Working-tree-whitespace-policy.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/12-Index-whitespace-policy.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/12-Index-whitespace-policy.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/12-Index-whitespace-policy.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/12-Index-whitespace-policy.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/13-Exact-candidate-postflight.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/13-Exact-candidate-postflight.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/13-Exact-candidate-postflight.log",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/13-Exact-candidate-postflight.log"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/after.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/after.json"
            ),
        ),
        (
            "run-21cfa731d434469f91d063385974eadf/before.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/run-21cfa731d434469f9"
                "1d063385974eadf/before.json"
            ),
        ),
        (
            "selection-binding.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/selection-binding.jso"
                "n"
            ),
        ),
        (
            "tcp.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/tcp.json"
            ),
        ),
        (
            "wp-persistence.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/wp-persistence.comman"
                "d.json"
            ),
        ),
        (
            "wp-persistence.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/wp-persistence.stderr"
                ".bin"
            ),
        ),
        (
            "wp-persistence.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "bundle-r2/verify-20261026T073348Z-7d8002e8a744/wp-persistence.stdout"
                ".bin"
            ),
        ),
    ),
    (
        "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
        "db-probe-20261026T071558Z-4f69f3cb5cb0/SHA256SUMS.txt"
    ): (
        (
            "candidate-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-identity.json"
            ),
        ),
        (
            "candidate-subject-check.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/candidate-subject-check.json"
            ),
        ),
        (
            "credential-access.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/credential-access.json"
            ),
        ),
        (
            "database-safety.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/database-safety.json"
            ),
        ),
        (
            "db-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-identity.json"
            ),
        ),
        (
            "db-readonly-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.command"
                ".json"
            ),
        ),
        (
            "db-readonly-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stderr."
                "bin"
            ),
        ),
        (
            "db-readonly-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-readonly-preflight.stdout."
                "bin"
            ),
        ),
        (
            "db-target-guard.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.command.json"
            ),
        ),
        (
            "db-target-guard.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stderr.bin"
            ),
        ),
        (
            "db-target-guard.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/db-target-guard.stdout.bin"
            ),
        ),
        (
            "docker-identity.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.command.json"
            ),
        ),
        (
            "docker-identity.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stderr.bin"
            ),
        ),
        (
            "docker-identity.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-identity.stdout.bin"
            ),
        ),
        (
            "docker-version.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.command.json"
            ),
        ),
        (
            "docker-version.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stderr.bin"
            ),
        ),
        (
            "docker-version.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/docker-version.stdout.bin"
            ),
        ),
        (
            "exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-manifest.json"
            ),
        ),
        (
            "exact-preflight.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.command.json"
            ),
        ),
        (
            "exact-preflight.inventory.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.inventory.jso"
                "n"
            ),
        ),
        (
            "exact-preflight.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stderr.bin"
            ),
        ),
        (
            "exact-preflight.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/exact-preflight.stdout.bin"
            ),
        ),
        (
            "operator.py",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/operator.py"
            ),
        ),
        (
            "probe-result.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/probe-result.json"
            ),
        ),
        (
            "tcp.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/tcp.json"
            ),
        ),
        (
            "wp-persistence.command.json",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.command.json"
            ),
        ),
        (
            "wp-persistence.stderr.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stderr.bin"
            ),
        ),
        (
            "wp-persistence.stdout.bin",
            (
                "docs/verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/"
                "db-probe-20261026T071558Z-4f69f3cb5cb0/wp-persistence.stdout.bin"
            ),
        ),
    ),
    ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/SHA256SUMS.txt"): (
        (
            "baseline-files.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/baseline-files.json"
            ),
        ),
        (
            "completion-assessment.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/completion-assessment.json"
            ),
        ),
        (
            "final-qa/candidate-final.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/candidate-final.json"
            ),
        ),
        (
            "final-qa/candidate-final.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/candidate-final.stderr.log"
            ),
        ),
        (
            "final-qa/candidate-final.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/candidate-final.stdout.log"
            ),
        ),
        (
            "final-qa/candidate-inventory.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/candidate-inventory.json"
            ),
        ),
        (
            "final-qa/governance.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/governance.json"
            ),
        ),
        (
            "final-qa/governance.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/governance.stderr.log"
            ),
        ),
        (
            "final-qa/governance.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/governance.stdout.log"
            ),
        ),
        (
            "final-qa/operator.py",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/operator.py"
            ),
        ),
        (
            "final-qa/whitespace-cached.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/whitespace-cached.json"
            ),
        ),
        (
            "final-qa/whitespace-cached.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/whitespace-cached.stderr.log"
            ),
        ),
        (
            "final-qa/whitespace-cached.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/whitespace-cached.stdout.log"
            ),
        ),
        (
            "final-qa/whitespace-worktree.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/whitespace-worktree.json"
            ),
        ),
        (
            "final-qa/whitespace-worktree.stderr.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/whitespace-worktree.stderr.log"
            ),
        ),
        (
            "final-qa/whitespace-worktree.stdout.log",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/final-qa/whitespace-worktree.stdout.log"
            ),
        ),
        (
            "README.md",
            ("docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/README.md"),
        ),
        (
            "source-db-identity.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/source-db-identity.json"
            ),
        ),
        (
            "source-exact-manifest.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/source-exact-manifest.json"
            ),
        ),
        (
            "source-preservation.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/source-preservation.json"
            ),
        ),
        (
            "source-pytest-assessment.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/source-pytest-assessment.json"
            ),
        ),
        (
            "source-result.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/source-result.json"
            ),
        ),
        (
            "verification-summary.json",
            (
                "docs/verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7"
                "/verification-summary.json"
            ),
        ),
    ),
}
SOURCE_CANDIDATE: dict[str, Any] = {
    "head": "c5fef6b18cd6b712b9b7c2f3feff2f1213f1aedc",
    "tree": "8d06a5e675771e51ad6eefbdda8038873161eb89",
    "logical_index_sha256": "e8549a7ff6dd1d143e0424b62794cdc47585b6cc789a53fd12a1d743105ce272",
    "staged_paths_sha256": "d912ffa8a5ecbdf294168f75970edfbe6594e7e873c3fa52fce72e27fc28ffc4",
    "staged_patch_sha256": "90de707978bf11252ff54dca072574efeda7df048d30bd28b491feaa4d13c22e",
    "evidence_aggregate": "c68e03c651f07d313515143d8502b7312ad0b0328ee91e57b8bd5d04d1450e76",
    "staged_path_count": 306,
    "historical_plan_raw_index_pin": (
        "ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d"
    ),
    "admitted_execution_raw_index_baseline": (
        "197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac"
    ),
    "raw_transition_status": "unproven",
    "source_admission_sha256": "f4ee1bb77998c5b0a3f020f505fbf54d304692427a616dec12791d0dadb1ebc3",
    "admission_observed_at": "2026-10-27T17:58:56.499413+00:00",
    "accepted_amendments": {
        "docs/plans/wp-pub-01-m1-raw-baseline-amendment.md": {
            "sha256": "039a46c8135c5f06834b0ecb14102d9aeed81c5a995b8cf92396bad61ee9fc11",
            "review": "docs/reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md",
            "human_acceptance": (
                "Chấp nhận amendment M1-RAW-BASELINE-01 cho GOV-EP-004 / WP-GOV-02."
            ),
        },
        "docs/plans/wp-pub-01-m1-protected-accounting-amendment.md": {
            "sha256": "46be7a7cca6db2544cb1352bc70d2aacbbac96d6221c2830787edc8e1af6a2e9",
            "review": "docs/reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r03.md",
            "human_acceptance": (
                "Chấp nhận amendment M1-PROTECTED-ACCOUNTING-01 cho GOV-EP-004 / WP-GOV-02."
            ),
        },
    },
    "historical_protected_aggregate": (
        "80113eba59069bd4ac54d790bb45838c2575480d93bed237b530e248d3c0b1f7"
    ),
    "authorized_current_protected_aggregate": (
        "a7600d386ce808475eb1b0559f4cfb4c62abdc04917bacb7eefe66dd0e01a1c3"
    ),
}
PROTECTED: dict[str, str] = {
    "docs/current.md": "c776e252f30930758b0fa6640bf2eded606aafc0b906b159c7fe10b026db22c1",
    "docs/plans/publication-remediation-tasks.md": (
        "dc4f5458a33af2baf026d0d6127667a6414a4c9ae6e9c97d8a957d26df6e7700"
    ),
    "docs/plans/publication-remediation.md": (
        "bc11db0877bf409d56484193f7baa8d8aadd4f8fbd89331c9d1f8798e8890cdb"
    ),
    "docs/review-snapshots/WP-PUB-01/wp-pub-01-2026-10-26-r01.json": (
        "3ab1cdffdd67fa64905b86db5b93aa3aa07d524d084697424a04539b71670558"
    ),
    "docs/reviews/WP-PUB-01/wp-pub-01-2026-10-26-r01.md": (
        "af7d895593d6455606ac4e151dd4d5c2351e16a254c8b6ebd0a5bfc269943ce3"
    ),
    "docs/work-packages/publication/WP-PUB-01.md": (
        "67ed9d56de64f7150418137502f1f6837269d701b657a1b6db6446ab7b6c9c79"
    ),
    "src/ai_lifecycle/workflow/service.py": (
        "dc039e2cfe67d2e3fe607c5d05890a57d18e5dd58c41c55025340fdc9d557e8d"
    ),
    "tests/unit/test_preexecution_diagnostics.py": (
        "5049a47e1dbe5d0082c5d4e015eeaece8cc6e2eafd53862dd6e04058afab0e6f"
    ),
}
# END INDEPENDENT M1 PINS


class InvalidPackage(ValueError):
    """A required integrity or safety proof failed; no repair is attempted."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidPackage(message)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode()


def clean_text(raw: bytes) -> str:
    text = raw.decode("utf-8")
    need(not text.startswith("\ufeff") and "\r" not in text, "expected UTF-8/LF, no BOM")
    need(text.endswith("\n") and not text.endswith("\n\n"), "expected one final newline")
    need(all(line == line.rstrip(" \t") for line in text.splitlines()), "trailing whitespace")
    return text


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def load_json(raw: bytes) -> dict[str, Any]:
    result = json.loads(clean_text(raw), object_pairs_hook=unique_object)
    need(isinstance(result, dict), "expected JSON object")
    need(raw == json_bytes(result), "noncanonical JSON encoding/order")
    return cast(dict[str, Any], result)


def identical(actual: Any, expected: Any) -> bool:
    """JSON booleans are not integer pins, including nested zero/one values."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            identical(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            identical(a, b) for a, b in zip(actual, expected, strict=True)
        )
    return bool(actual == expected)


def relative_path(value: str) -> tuple[str, ...]:
    need(isinstance(value, str) and bool(value), "empty/non-text relative path")
    parts = value.split("/")
    reserved = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    reserved |= {f"{prefix}{n}" for prefix in ("COM", "LPT") for n in range(1, 10)}
    reserved |= {prefix + n for prefix in ("COM", "LPT") for n in "\u00b9\u00b2\u00b3"}
    need(not value.startswith("/") and "\\" not in value and ":" not in value, "unsafe path")
    for part in parts:
        need(part not in {"", ".", ".."}, "dot/empty path component")
        need(not part.endswith((".", " ")), "aliased path component")
        need(not any(ord(char) < 32 or char in '<>"|?*' for char in part), "unsafe filename")
        need(part.split(".", 1)[0].upper() not in reserved, "Windows device path")
    return tuple(parts)


class _WinFS:
    """No-follow relative NT opens; deny write/delete sharing on every held handle.

    A directory cannot be swapped, renamed or made a reparse point while its
    handle is held. FILE_CREATE atomically creates directories/files relative
    to those handles; no mkdir-then-follow or check-then-open pathname window.
    All handles remain held through the operation and are closed on failure.
    """

    def __init__(self) -> None:
        from ctypes import wintypes as w

        class UnicodeString(ctypes.Structure):
            _fields_ = [("length", w.USHORT), ("maximum", w.USHORT), ("buffer", w.LPWSTR)]

        class ObjectAttributes(ctypes.Structure):
            _fields_ = [
                ("length", w.ULONG),
                ("root", w.HANDLE),
                ("name", ctypes.POINTER(UnicodeString)),
                ("attributes", w.ULONG),
                ("security", ctypes.c_void_p),
                ("quality", ctypes.c_void_p),
            ]

        class IoStatus(ctypes.Structure):
            _fields_ = [("status", ctypes.c_void_p), ("information", ctypes.c_size_t)]

        class FileInformation(ctypes.Structure):
            _fields_ = [
                ("attributes", w.DWORD),
                ("created", w.FILETIME),
                ("accessed", w.FILETIME),
                ("written", w.FILETIME),
                ("volume", w.DWORD),
                ("size_high", w.DWORD),
                ("size_low", w.DWORD),
                ("links", w.DWORD),
                ("index_high", w.DWORD),
                ("index_low", w.DWORD),
            ]

        self.w = w
        self.UnicodeString = UnicodeString
        self.ObjectAttributes = ObjectAttributes
        self.IoStatus = IoStatus
        self.FileInformation = FileInformation
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.native = ctypes.WinDLL("ntdll", use_last_error=True)
        self.kernel.CreateFileW.argtypes = [
            w.LPCWSTR,
            w.DWORD,
            w.DWORD,
            ctypes.c_void_p,
            w.DWORD,
            w.DWORD,
            w.HANDLE,
        ]
        self.kernel.CreateFileW.restype = w.HANDLE
        self.kernel.CloseHandle.argtypes = [w.HANDLE]
        self.kernel.CloseHandle.restype = w.BOOL
        self.kernel.GetFileInformationByHandle.argtypes = [
            w.HANDLE,
            ctypes.POINTER(FileInformation),
        ]
        self.kernel.GetFileInformationByHandle.restype = w.BOOL
        self.kernel.ReadFile.argtypes = [
            w.HANDLE,
            ctypes.c_void_p,
            w.DWORD,
            ctypes.POINTER(w.DWORD),
            ctypes.c_void_p,
        ]
        self.kernel.ReadFile.restype = w.BOOL
        self.kernel.WriteFile.argtypes = self.kernel.ReadFile.argtypes
        self.kernel.WriteFile.restype = w.BOOL
        self.kernel.SetFilePointerEx.argtypes = [
            w.HANDLE,
            ctypes.c_longlong,
            ctypes.c_void_p,
            w.DWORD,
        ]
        self.kernel.SetFilePointerEx.restype = w.BOOL
        self.kernel.SetEndOfFile.argtypes = [w.HANDLE]
        self.kernel.SetEndOfFile.restype = w.BOOL
        self.kernel.FlushFileBuffers.argtypes = [w.HANDLE]
        self.kernel.FlushFileBuffers.restype = w.BOOL
        self.native.NtCreateFile.argtypes = [
            ctypes.POINTER(w.HANDLE),
            w.DWORD,
            ctypes.POINTER(ObjectAttributes),
            ctypes.POINTER(IoStatus),
            ctypes.c_void_p,
            w.ULONG,
            w.ULONG,
            w.ULONG,
            w.ULONG,
            ctypes.c_void_p,
            w.ULONG,
        ]
        self.native.NtCreateFile.restype = ctypes.c_long
        self.native.RtlNtStatusToDosError.argtypes = [ctypes.c_long]
        self.native.RtlNtStatusToDosError.restype = w.ULONG
        self.handles: list[int] = []
        self.dirs: dict[Path, int] = {}

    def __enter__(self) -> _WinFS:
        return self

    def __exit__(self, *args: object) -> None:
        for handle in reversed(self.handles):
            self.kernel.CloseHandle(handle)

    def _admit(self, handle: int, directory: bool) -> int:
        self.handles.append(handle)
        info = self.FileInformation()
        if not self.kernel.GetFileInformationByHandle(handle, ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        need(not info.attributes & 0x400, "reparse point forbidden")
        need(bool(info.attributes & 0x10) == directory, "wrong filesystem object type")
        if not directory:
            need(info.links == 1 and not info.attributes & 0x40, "hardlink/device forbidden")
        return handle

    def _open(
        self,
        parent: int,
        name: str,
        directory: bool,
        create: bool = False,
        *,
        modify: bool = False,
    ) -> int:
        relative_path(name)
        need("/" not in name, "native open requires one component")
        buffer = ctypes.create_unicode_buffer(name)
        length = len(name.encode("utf-16-le"))
        text = self.UnicodeString(length, length + 2, ctypes.cast(buffer, self.w.LPWSTR))
        attributes = self.ObjectAttributes(
            ctypes.sizeof(self.ObjectAttributes),
            parent,
            ctypes.pointer(text),
            0,
            None,
            None,
        )
        status = self.IoStatus()
        result = self.w.HANDLE()
        # FILE_LIST_DIRECTORY participates in sharing checks; metadata-only
        # directory handles do not prevent rename on Windows.
        access = 0x100080 | (1 if directory else (0x40000000 if create else 0x80000000))
        need(not modify or (not directory and not create), "invalid replacement handle request")
        if modify:
            access |= 0x40000000
        code = self.native.NtCreateFile(
            ctypes.byref(result),
            access,
            ctypes.byref(attributes),
            ctypes.byref(status),
            None,
            0x80,
            0 if modify else 1,
            2 if create else 1,
            0x200020 | (1 if directory else 0x40),
            None,
            0,
        )
        if code < 0:
            error = ctypes.WinError(self.native.RtlNtStatusToDosError(code))
            error.filename = name
            raise error
        need(bool(result.value), "native file handle unavailable")
        assert result.value is not None
        return self._admit(int(result.value), directory)

    def directory(self, path: Path) -> int:
        need(
            path.is_absolute() and bool(path.drive) and not path.drive.startswith("\\"),
            "local absolute path required",
        )
        need(".." not in path.parts, "dot traversal forbidden")
        if path in self.dirs:
            return self.dirs[path]
        anchor = Path(path.anchor)
        if anchor not in self.dirs:
            handle = self.kernel.CreateFileW(str(anchor), 0x100081, 1, None, 3, 0x02200000, None)
            if handle == ctypes.c_void_p(-1).value:
                raise ctypes.WinError(ctypes.get_last_error())
            self.dirs[anchor] = self._admit(int(handle), True)
        current = anchor
        for name in path.parts[1:]:
            next_path = current / name
            if next_path not in self.dirs:
                self.dirs[next_path] = self._open(self.dirs[current], name, True)
                aliases = [
                    item.name
                    for item in current.iterdir()
                    if item.name.casefold() == name.casefold()
                ]
                need(aliases == [name], "case-aliased directory")
            current = next_path
        return self.dirs[path]

    def mkdir(self, path: Path) -> int:
        parent = self.directory(path.parent)
        handle = self._open(parent, path.name, True, True)
        self.dirs[path] = handle
        return handle

    def read(self, path: Path, limit: int) -> bytes:
        handle = self._open(self.directory(path.parent), path.name, False)
        info = self.FileInformation()
        need(
            bool(self.kernel.GetFileInformationByHandle(handle, ctypes.byref(info))),
            "file stat failed",
        )
        size = (int(info.size_high) << 32) | int(info.size_low)
        need(size <= limit, "input exceeds bound")
        output = bytearray()
        while True:
            buffer = ctypes.create_string_buffer(min(1024 * 1024, limit + 1 - len(output)))
            count = self.w.DWORD()
            if not self.kernel.ReadFile(handle, buffer, len(buffer), ctypes.byref(count), None):
                raise ctypes.WinError(ctypes.get_last_error())
            if not count.value:
                break
            output.extend(buffer.raw[: count.value])
            need(len(output) <= limit, "input exceeds bound")
        need(len(output) == size, "file size changed")
        return bytes(output)

    def write_new(self, path: Path, raw: bytes) -> None:
        handle = self._open(self.directory(path.parent), path.name, False, True)
        for offset in range(0, len(raw), 1024 * 1024):
            block = raw[offset : offset + 1024 * 1024]
            buffer = ctypes.create_string_buffer(block)
            count = self.w.DWORD()
            if not self.kernel.WriteFile(handle, buffer, len(block), ctypes.byref(count), None):
                raise ctypes.WinError(ctypes.get_last_error())
            need(count.value == len(block), "short write; partial output preserved")

    def replace_existing(self, path: Path, expected: bytes, replacement: bytes) -> None:
        """Explicit M2 helper only; validation/default CLI never calls this.

        Verify and replace through one exclusive no-follow file handle. The
        journal caller must record intent first and preserve partial output on
        any failure; there is no retry, rollback or creation of a missing file.
        """
        handle = self._open(self.directory(path.parent), path.name, False, modify=True)
        current = bytearray()
        while True:
            buffer = ctypes.create_string_buffer(min(1024 * 1024, len(expected) + 1 - len(current)))
            count = self.w.DWORD()
            if not self.kernel.ReadFile(handle, buffer, len(buffer), ctypes.byref(count), None):
                raise ctypes.WinError(ctypes.get_last_error())
            if not count.value:
                break
            current.extend(buffer.raw[: count.value])
            need(len(current) <= len(expected), "replacement predecessor size drift")
        need(bytes(current) == expected, "replacement predecessor bytes drift")
        if not self.kernel.SetFilePointerEx(handle, 0, None, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        for offset in range(0, len(replacement), 1024 * 1024):
            block = replacement[offset : offset + 1024 * 1024]
            count = self.w.DWORD()
            buffer = ctypes.create_string_buffer(block)
            if not self.kernel.WriteFile(handle, buffer, len(block), ctypes.byref(count), None):
                raise ctypes.WinError(ctypes.get_last_error())
            need(count.value == len(block), "short replacement write; journal remains incomplete")
        if not self.kernel.SetEndOfFile(handle) or not self.kernel.FlushFileBuffers(handle):
            raise ctypes.WinError(ctypes.get_last_error())


class SafeReads:
    """Hold Windows no-follow handles for the entire validation operation."""

    def __init__(self) -> None:
        need(os.name == "nt", "race-safe source validation requires Windows native handles")
        self.windows = _WinFS()
        self.cache: dict[Path, bytes] = {}

    def __enter__(self) -> SafeReads:
        return self

    def __exit__(self, *args: object) -> None:
        self.windows.__exit__(*args)

    def read(self, path: Path, limit: int) -> bytes:
        if path in self.cache:
            need(len(self.cache[path]) <= limit, "input exceeds bound")
            return self.cache[path]
        raw = self.windows.read(path, limit)
        aliases = [
            item.name
            for item in path.parent.iterdir()
            if item.name.casefold() == path.name.casefold()
        ]
        need(aliases == [path.name], "case-aliased input file")
        need(len(raw) <= limit, "input exceeds bound")
        self.cache[path] = raw
        return raw

    def inventory(self, root: Path) -> set[str]:
        found: set[str] = set()

        def visit(directory: Path) -> None:
            self.windows.directory(directory)
            need(not directory.is_symlink() and not directory.is_junction(), "linked directory")
            for path in directory.iterdir():
                relative = path.relative_to(root).as_posix()
                relative_path(relative)
                info = path.lstat()
                need(
                    not stat.S_ISLNK(info.st_mode)
                    and not getattr(info, "st_file_attributes", 0) & 0x400,
                    "linked entry",
                )
                if stat.S_ISDIR(info.st_mode):
                    visit(path)
                else:
                    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "nonordinary entry")
                    found.add(relative)

        visit(root)
        need(len(found) == len({name.casefold() for name in found}), "case collision")
        return found


def actual_runtime() -> dict[str, Any]:
    return {
        **RUNTIME,
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "zlib_compile_version": zlib.ZLIB_VERSION,
        "zlib_runtime_version": zlib.ZLIB_RUNTIME_VERSION,
    }


def canonical_tar(payloads: dict[str, bytes]) -> bytes:
    result = bytearray()
    for name in sorted(payloads, key=lambda value: value.encode()):
        relative_path(name)
        raw = payloads[name]
        info = tarfile.TarInfo(name)
        info.size, info.mode = len(raw), 0o644
        info.uid = info.gid = info.mtime = 0
        info.uname = info.gname = ""
        result.extend(info.tobuf(format=tarfile.USTAR_FORMAT, encoding="utf-8", errors="strict"))
        result.extend(raw)
        result.extend(b"\0" * (-len(raw) % 512))
    result.extend(b"\0" * 1024)
    result.extend(b"\0" * (-len(result) % 10240))
    return bytes(result)


def package_bytes(payloads: dict[str, bytes]) -> bytes:
    need(actual_runtime() == RUNTIME, "build runtime differs from independent pin")
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", compresslevel=9, mtime=0) as stream:
        stream.write(canonical_tar(payloads))
    return buffer.getvalue()


def checksum_relationships(payloads: dict[str, bytes]) -> list[dict[str, Any]]:
    result = []
    for declaring, rows in sorted(CHECKSUM_ROWS.items()):
        actual = payloads[declaring].splitlines(keepends=True)
        need(len(actual) == len(rows), "checksum relationship count differs")
        for line, ((spelling, target), raw) in enumerate(zip(rows, actual, strict=True), 1):
            relative_path(spelling)
            need(
                (PurePosixPath(declaring).parent / spelling).as_posix() == target,
                "checksum namespace",
            )
            match = re.fullmatch(rb"([a-f0-9]{64})  ([^\r\n]+)(?:\r?\n)?", raw)
            need(match is not None, "unsupported checksum syntax")
            assert match is not None
            expected = PINS[target][1]
            need(
                match[2].decode("utf-8") == spelling and match[1].decode() == expected,
                "checksum declaration differs",
            )
            need(sha(payloads[target]) == expected, "checksum target differs")
            result.append(
                {
                    "declaring_path": declaring,
                    "declaring_size": PINS[declaring][0],
                    "declaring_sha256": PINS[declaring][1],
                    "syntax": "sha256sum",
                    "line_1_based": line,
                    "raw_row_sha256": sha(raw),
                    "original_target_spelling": spelling,
                    "resolved_target": target,
                    "algorithm": "sha256",
                    "expected_digest": expected,
                    "target_size": PINS[target][0],
                }
            )
    return result


def validate_payloads(payloads: dict[str, bytes]) -> None:
    need(set(payloads) == set(PINS), "wrong original member inventory")
    need(len(PINS) == len({name.casefold() for name in PINS}), "case-aliased original inventory")
    aggregate = hashlib.sha256()
    for path, (size, digest, _mode, oid) in sorted(PINS.items()):
        relative_path(path)
        raw = payloads[path]
        need(len(raw) == size and sha(raw) == digest, "original pin differs: " + path)
        need(
            hashlib.sha1(b"blob " + str(size).encode() + b"\0" + raw).hexdigest() == oid,
            "original Git blob differs",
        )
        aggregate.update(path.encode() + b"\0" + raw)
    need(
        aggregate.hexdigest() == SOURCE_CANDIDATE["evidence_aggregate"],
        "original aggregate differs",
    )
    checksum_relationships(payloads)


def tar_limit() -> int:
    size = sum(512 + ((value[0] + 511) // 512) * 512 for value in PINS.values()) + 1024
    return ((size + 10239) // 10240) * 10240


def unpack(stored: bytes) -> dict[str, bytes]:
    limit = tar_limit()
    need(len(stored) <= limit + 65536, "compressed input exceeds bound")
    need(stored[:10] == b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff", "noncanonical gzip header")
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(stored, limit + 1)
    need(len(raw) == limit and decoder.eof, "truncated/oversized compressed stream")
    need(not decoder.unused_data and not decoder.unconsumed_tail, "extra gzip stream/trailing data")
    payloads: dict[str, bytes] = {}
    with tarfile.open(
        fileobj=io.BytesIO(raw), mode="r:", encoding="utf-8", errors="strict"
    ) as archive:
        for item in archive:
            relative_path(item.name)
            need(item.name in PINS and item.name not in payloads, "extra/duplicate member")
            need(
                item.type == tarfile.REGTYPE and not item.linkname and not item.pax_headers,
                "nonordinary member",
            )
            need(item.size == PINS[item.name][0], "incorrect member size")
            stream = archive.extractfile(item)
            need(stream is not None, "missing member payload")
            assert stream is not None
            with stream:
                payloads[item.name] = stream.read(item.size + 1)
    validate_payloads(payloads)
    need(raw == canonical_tar(payloads), "noncanonical USTAR order/metadata/padding")
    need(stored == package_bytes(payloads), "compressed bytes differ under pinned runtime")
    return payloads


def original(path: str) -> dict[str, Any]:
    size, digest, mode, oid = PINS[path]
    return {
        "original_logical_path": path,
        "member": path,
        "original_size": size,
        "original_sha256": digest,
        "git_mode": mode,
        "git_oid": oid,
        "role": "affected-successor" if path in AFFECTED else "clean-retained",
    }


def successor_mapping(path: str) -> dict[str, Any]:
    return {
        **original(path),
        "reference_type": "json" if path.endswith(".json") else "text",
        "package_path": PACKAGE,
        "provenance_manifest_path": MANIFEST,
    }


def build_manifest(payloads: dict[str, bytes], stored: bytes, created_at: str) -> dict[str, Any]:
    validate_payloads(payloads)
    return {
        "schema": "evidence-package-v1",
        "task_id": TASK,
        "work_package_id": WORK_PACKAGE,
        "source_directory": SOURCE,
        "source_candidate": SOURCE_CANDIDATE,
        "package": {
            "path": PACKAGE,
            "stored_size": len(stored),
            "stored_sha256": sha(stored),
            "profile": RUNTIME,
        },
        "originals": [original(path) for path in sorted(PINS)],
        "original_checksum_relationships": checksum_relationships(payloads),
        "successors": [successor_mapping(path) for path in sorted(AFFECTED)],
        "authorization_reference": {"path": AUTHORITY, "sha256": AUTHORITY_SHA256},
        "supersession_role": ROLE,
        "created_at": created_at,
        "build_runtime": RUNTIME,
    }


def successor_bytes(path: str, manifest: dict[str, Any], manifest_raw: bytes) -> bytes:
    descriptor = {
        "schema": "evidence-reference-v1",
        "kind": "historical-evidence-reference",
        "task_id": TASK,
        **original(path),
        "package_path": PACKAGE,
        "package_sha256": manifest["package"]["stored_sha256"],
        "provenance_manifest_path": MANIFEST,
        "provenance_manifest_sha256": sha(manifest_raw),
        "supersession_role": ROLE,
        "historical_claims": (
            "Original report/checksum invento"
            "ry/output retained; no checks re"
            "run or old verdicts changed."
        ),
    }
    if path.endswith(".json"):
        return json_bytes(descriptor)
    parent = PurePosixPath(path).parent.as_posix()
    package_link = os.path.relpath(PACKAGE, parent).replace("\\", "/")
    manifest_link = os.path.relpath(MANIFEST, parent).replace("\\", "/")
    text = (
        "# Historical evidence successor reference\n\n"
        "The original report/checksum inventory/output is retained in the archive.\n"
        "Historical claims are unchanged. This storage migration reruns no checks\n"
        "and changes no old verdicts. This notice is not executable historical code.\n\n"
        f"[Retained archive]({package_link}); [provenance]({manifest_link}).\n\n"
        "<!-- evidence-reference-v1:begin -->\n```json\n"
        + json_bytes(descriptor).decode()
        + "```\n<!-- evidence-reference-v1:end -->\n"
    )
    return text.encode()


def validate(root: Path, manifest_path: Path, *, retention_only: bool = False) -> dict[str, bytes]:
    root = root.absolute()
    need(manifest_path.absolute() == root / MANIFEST, "wrong manifest location")
    with SafeReads() as reader:
        raw = reader.read(root / MANIFEST, 2 * 1024 * 1024)
        manifest = load_json(raw)
        need(
            sha(reader.read(root / ADMISSION, 2 * 1024 * 1024)) == ADMISSION_SHA256,
            "M1 admission identity differs",
        )
        need(
            sha(reader.read(root / AUTHORITY, 65536)) == AUTHORITY_SHA256,
            "implementation grant identity differs",
        )
        stored = reader.read(root / PACKAGE, tar_limit() + 65536)
        payloads = unpack(stored)
        timestamp = manifest.get("created_at")
        need(isinstance(timestamp, str), "missing creation timestamp")
        assert isinstance(timestamp, str)
        observed = dt.datetime.fromisoformat(timestamp)
        need(
            observed.tzinfo is not None and observed.utcoffset() == dt.timedelta(0),
            "timestamp must have UTC offset",
        )
        need(
            type(manifest.get("package", {}).get("stored_size")) is int,
            "package size must be integer",
        )
        need(
            identical(manifest, build_manifest(payloads, stored, timestamp)),
            "provenance differs from independent pins",
        )
        for path, digest in PROTECTED.items():
            need(
                sha(reader.read(root / path, 8 * 1024 * 1024)) == digest,
                "protected non-evidence drift: " + path,
            )
        expected_inventory = {path.removeprefix(SOURCE + "/") for path in PINS}
        need(reader.inventory(root / SOURCE) == expected_inventory, "source inventory differs")
        for path, pin in sorted(PINS.items()):
            if path in AFFECTED and retention_only:
                continue
            current = reader.read(root / path, max(pin[0], 16384))
            if path in AFFECTED:
                clean_text(current)
                need(current == successor_bytes(path, manifest, raw), "successor differs: " + path)
            else:
                need((len(current), sha(current)) == pin[:2], "clean original differs: " + path)
        need(reader.inventory(root / SOURCE) == expected_inventory, "source inventory changed")
    return payloads


def extract(payloads: dict[str, bytes], destination: Path, repository: Path) -> None:
    validate_payloads(payloads)
    need(destination.is_absolute(), "extraction requires an absolute destination")
    need(".." not in destination.parts, "dot traversal forbidden")
    repository = repository.absolute()
    need(not destination.is_relative_to(repository), "extraction inside repository forbidden")
    need(os.name == "nt", "race-safe extraction currently requires Windows native handles")
    with _WinFS() as filesystem:
        filesystem.directory(destination.parent)
        filesystem.mkdir(destination)
        created = {destination}
        for name, raw in sorted(payloads.items()):
            parts = relative_path(name)
            current = destination
            for part in parts[:-1]:
                current /= part
                if current not in created:
                    filesystem.mkdir(current)
                    created.add(current)
            filesystem.write_new(current / parts[-1], raw)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--retention-only", action="store_true")
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args(argv)
    try:
        root = Path(__file__).absolute().parents[1]
        need(
            not (args.retention_only and args.extract),
            "retention-only cannot claim final extraction",
        )
        payloads = validate(root, args.manifest.absolute(), retention_only=args.retention_only)
        if args.extract:
            extract(payloads, args.extract, root)
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "mode": "retention-only" if args.retention_only else "final",
                    "originals": len(payloads),
                    "successors": 0 if args.retention_only else len(AFFECTED),
                    "checksum_relationships": sum(map(len, CHECKSUM_ROWS.values())),
                    "historical_checks_rerun": False,
                },
                sort_keys=True,
            )
        )
        return 0
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        EOFError,
        tarfile.TarError,
        zlib.error,
    ) as error:
        print(
            json.dumps(
                {"status": "FAIL", "error_type": type(error).__name__, "error": str(error)},
                sort_keys=True,
            )
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
