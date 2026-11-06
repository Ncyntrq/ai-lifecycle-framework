# RCA — M2 cached whitespace FAIL/1

Ngày 2026-11-05 (Asia/Bangkok). **RCA_COMPLETE. M2 vẫn BLOCKED, chưa READY_FOR_REVIEW.**
Đây là phân tích evidence đã lưu, không phải independent review, phê duyệt,
implementation hoặc thực thi lại gate. Chỉ tạo báo cáo/evidence/handoff mới.
Mọi file có trước, checker, recipe, candidate, index và ngân sách giữ nguyên.

Trong báo cáo, “có trước M2” nghĩa là có trong baseline admission M2 trước các
canonical substitutions và ngoài namespace outputs của M2; đây không phải lời
khẳng định có snapshot per-file trước mọi lệnh bootstrap của session. Hashes M1,
archived subjects và nguồn task cũ bổ sung provenance, nhưng không xác định actor
hay timestamp ghi file. Đối với G3 README, archived revision còn thiếu LF cuối so
với baseline admission M2; hai state không được nhập làm một.

## Kết luận

Lỗi trực tiếp là 26.714 CRLF-only trailing-whitespace findings và một blank line
thừa ở EOF trên 37 đường dẫn ordinary evidence. Cả 26.715 diagnostics đều đủ
điều kiện về *loại* theo parser, nhưng không có *category proof* mà policy cho
phép. Checker từ chối đúng với FAIL/1, không phải lỗi parser hay integrity.

Nguyên nhân gốc vận hành là final selected subject mở rộng từ 959 lên 1.151 files
qua import toàn bộ review records/archives và đệ quy Markdown dependencies, nhưng
không có disposition/representation tương ứng cho các raw artifact ngoài fixed
629-member/15-reference retention contract. “Không thêm replacement” đã bị nhầm
với “không mở rộng subject cần admission”: raw artifact được giữ nguyên vẫn có
thể tạo findings khi được đưa thêm vào isolated index.

Không có bằng chứng M2 tạo CRLF trên 37 files: cả 37 khớp baseline trước M2,
canonical bytes và candidate bytes. Bảy COMMIT-A artifacts còn khớp baseline M1;
30 artifact GOV-CE xuất hiện sau các baseline M1 nhưng trước M2. Không path nào
nằm trong 629 originals, 15 replacement paths hoặc 959-file M1 selected floor.
Không path nào có trong HEAD. Người/transport ban đầu ghi CRLF chưa được xác định;
không suy diễn lỗi serialization cho một công cụ cụ thể.

## Evidence và cách kiểm tra

Nguồn chính: [result đã nhận](../long-path-recovery-01/result.json),
[finding summary gốc](../long-path-recovery-01/finding-summary.json), raw cached
JSON/stdout/stderr đã lưu trong native archive, frozen manifest SHA-256
`9cbd6b707649121256086107e2799f2b08c7cece559b1b4330595d5b29e7f901`, inclusion-map
và executed recipe của M2 attempt-04, M1 manifest
`b107c438b96a3786a195222c6886ae4c04fa71cc5140f82190f21ab3c1725ce4`, ba baseline
M1/M1-supplement/M2, hai provenance contracts, năm bundle READMEs và inventories,
checker/policy, bốn v2 archive có subjects liên quan.

[Source identities](analysis-v2/source-identities.json) pin các nguồn bên ngoài;
[path analysis](analysis-v2/path-analysis.json) có hash/size, nguyên nhân, baseline
và incoming links cho đủ 37 paths. [Full line ledger](analysis-v2/all-ineligible-findings.jsonl.gz)
bao phủ đủ 26.715 `(path,line,type)` cùng nguyên nhân byte và line hash; không
chạy lại checker để tạo ledger này. [Metadata ledger](analysis-v2/metadata-ledger.json)
và [review bindings](analysis-v2/review-bindings.json) phân biệt original, historical
revision và current representation. Các output pass đầu trước phát hiện G3 drift
được giữ lại; `analysis-v2` là phân tích hoàn chỉnh có ghi nhận discrepancy đó.

Đã thực hiện: raw-report reconciliation; kiểm tra trực tiếp mọi line diagnostic;
so SHA-256/size với baseline/candidate; đối chiếu membership, inclusion reasons,
metadata và archived payloads; read-only governance checker PASS/0, 50 bindings,
năm warning lịch sử. Không gate retry, không chạy QA recipe lịch sử, không pytest,
full runner, DB, staging hoặc package preparation/extraction mới.

## 1. Ý nghĩa chính xác của ineligible

Trong `scripts/check_git_whitespace.py`, `parse_diagnostics` kiểm tra path/line và
content diagnostic khớp selected bytes. CRLF-only chỉ type-eligible nếu byte cuối
line là CR trước LF, trước CR không có space/tab/CR. EOF chỉ type-eligible nếu từ
line đó trở đi chỉ có các line rỗng hoặc CR. Phân tích từng line xác nhận đủ hai
điều kiện này cho toàn bộ 26.715 findings.

Sau `Integrity.validate`, checker chỉ gọi `Integrity.proof` với type-eligible
findings. Proof được chấp nhận cho: valid retained review record; valid review
archive có independent anchor/history; hoặc đúng recovery namespace với anchor,
inventory digest/copy mapping/hash/size hợp lệ. Ordinary evidence ở
`docs/verification-evidence/` không tự trở thành loại được miễn chỉ vì có hash,
được copy, là baseline, chứa kết quả PASS hoặc được v2 archive lưu làm subject.
README/CONVENTIONS không có exemption. `proof()` cho 37 paths này không thuộc
record/archive/recovery branch, trả None. Tất cả saved finding có `proof:null`.

Do đó **type-eligible không đồng nghĩa policy-eligible**. `ineligible` không nói
file bị hỏng, giả mạo, không được phép giữ, hay review lịch sử vô hiệu; nó nói
finding không có proof thuộc đúng loại mà whitespace exception cho phép.
Không có parser errors/integrity failures trong lần FAIL/1 này.

Native raw Git exit 2 có diagnostics; policy exit 1 vì còn ineligible. Có thêm
406 eligible findings với proof hợp lệ. Integrity PASS không chứng minh mọi raw
artifact được miễn whitespace, cũng không xác nhận tất cả checksum nội dung
trong các artifact lịch sử. Hai tầng này phải giữ riêng.

## 2. Phân loại đủ paths và nguồn gốc

Mọi path dưới đây là **canonical live evidence pathname**, mang **nội dung
historical/preserved evidence**; không phải product/Core/Plugin source. Hai khái
niệm này đồng thời đúng. Không path nào trong 37 có suffix `preserved/current.md`:
lỗi origin-classification trước đó là lỗi recipe riêng; dữ liệu hiện tại là các
raw outputs được kéo vào closure sau khi lỗi đó được sửa.

Có ba artifact tự nó là baseline.json: SPEC, WP-AMENDMENT và WP-INTEGRATION.
“Có trong baseline trước M2” áp dụng cho cả 37, khác với “là một baseline file”.
M2 tạo seed/index/manifest/operation receipts và sự mở rộng selection; M2 không
tạo hay đổi các bytes gây findings trên 37 paths.

| Nhóm/prefix dưới docs/verification-evidence | Paths có findings | Findings | Nguyên nhân | Có trước |
| --- | ---: | ---: | --- | --- |
| COMMIT-A/20261026-a3-stat-cache-failure | 7 | 4.085 | CRLF-only | M1 và M2 baseline |
| GOV-CE-001-RUNTIME-PILOT-G3-20261105 | 2 | 44 | 43 CRLF + 1 EOF LF | M2 baseline |
| GOV-CE-001-RUNTIME-PILOT-SPEC-20261105 | 13 | 3.529 | CRLF-only | M2 baseline |
| GOV-CE-001-WP-AMENDMENT-20261105 | 5 | 8.860 | CRLF-only | M2 baseline |
| GOV-CE-001-WP-INTEGRATION-20261105 | 10 | 10.197 | CRLF-only | M2 baseline |
| Tổng | 37 | 26.715 | 26.714 CRLF + 1 EOF | Không artifact do M2 phát sinh |

## 3. Vì sao vào cached gate trong khi index canonical được bảo toàn

Index canonical vẫn SHA-256
`d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73`, cached
patch canonical rỗng. Gate chạy tại independent candidate root; index của nó là
`a3bd859accf4f20ddfc255fb1e278852e53157feb806f4498e709745d92c09af`.
Selected tree là `c76f85a951e6c357d5a3c739813061b3017c562e`, HEAD là
`d5f1df91570438b9b79e654d3ddabf8ff8c2637f`. Cached raw diff so HEAD với selected
tree của **index độc lập này**, không phải canonical index. Vì cả 37 không có
trong HEAD, raw bytes của chúng trở thành additions trong cached comparison.
Không có mâu thuẫn với bảo toàn canonical index; không phải canonical staging.

Recipe thực tế: lấy 959 M1 paths làm floor; overlay bytes hiện tại; import mọi
review/archived review có trước theo M2 baseline; thêm M2 receipts; đọc mọi local
Markdown link đệ quy và thêm target. Inclusion map ghi reason và 2.860 mục
link/namespace. Delta membership là 192 paths; đủ 37 nằm trong delta.

COMMIT-A root README đã có trong M1 floor và bytes còn khớp; links từ nó và
source/README dẫn đến bảy raw artifacts. Bốn root GOV-CE đi vào từ các review
records/runtime plan/governance plan và acceptance block hiện tại của current.md;
links đến qa/manifest kéo thêm raw artifacts. Incoming edges cụ thể nằm trong
path-analysis, không suy đoán từ tên file. Origin mapping sửa cách resolve link
của copy, không tạo CRLF và không có quyền exemption cho native targets.

M1 PASS áp dụng subject 959 paths, không chứng nhận subject 1.151 paths. Đặc biệt
M1 có root COMMIT-A README nhưng không có bảy linked raw targets; summary link-QA
736 links không đủ chứng minh closure hiện tại. Phân tích này không đổi verdict
M1 hoặc xác định lỗi implementation của link-QA cũ khi chưa có proof đầy đủ;
chỉ chỉ ra khác biệt membership và giới hạn có thể chứng minh của kết quả cũ.

## 4. Chuỗi nguyên nhân và kết quả cũ

Các QA packets WP/SPEC kiểm tra scoped tracked documentation/additions và
UTF-8/whitespace của subject được nêu; không chạy cached exact admission cho
chính các JSON/stdout receipts được tạo sau đó. Vì vậy scoped PASS có trước và
FAIL/1 hiện tại là hai phép đo trên hai subjects khác nhau. “Có accepted review”
không mở rộng accepted whitespace exception sang ordinary evidence.

Timeout index-pack và long-path stderr là blockers kỹ thuật xảy ra trước bước
phân loại đầy đủ; không phải nguồn phát sinh 26.715 findings. Timeout recovery
đã có valid manifest. Long-path recovery chỉ làm Git truy cập được các attribute
locations vốn được chứng minh absent. Raw stdout giữa ERROR/2 cũ và FAIL/1 mới
**byte-identical**; stderr chuyển từ 10.203 bytes sang rỗng, parser sau đó phân
loại được findings. Không diagnostic nào bị giấu; ERROR/2 cũ vẫn nguyên giá trị.

## 5. Metadata discrepancy độc lập: G3 README

G3 manifest ghi README 4.664 bytes, SHA-256
`9fbf82db20411b23ef2ad8637c9dce376d68c39eb371cbc24feb960eb09a061a`.
V2 archive G3 giữ đúng payload 4.664 bytes đó. Canonical/M2 baseline/candidate
README là 4.665 bytes, SHA-256
`a10ac9af6352b210b6c054a3e4c2a4e834bde79f28058eb444664e99cd2fc427`, thêm một LF
cuối. So sánh trừ một byte trong bộ nhớ khớp archive/manifest; không ghi file
normalized hay “khôi phục” gì. Actor, command và thời điểm exact tạo delta chưa
được xác định. Delta đã tồn tại trước M2, cũng chính là một EOF finding hiện tại.

Archive vẫn là historical subject hợp lệ; acceptance đó không tự bao phủ byte
LF bổ sung hiện tại. Trong 71 bundle subjects của bốn archive, 70 khớp live,
một là discrepancy README này. Audit các explicit metadata tables có 101 internal
declarations khớp, một discrepancy và 19 outward historical declarations (không
đánh đồng với checksum của repository hiện tại). Không tự sửa manifest/archive
hay gắn lại review. Remediation phải giữ và ghi rõ **hai identity/revision views**.

## 6. Phương án remediation tối thiểu cụ thể — CHỈ ĐỀ XUẤT

Không có code fix cần thiết cho checker. Không dùng path/hash whitelist, bỏ qua
CRLF, sửa config eligibility, trim bytes, reserialize inventories, regenerate
old archive, hoặc xóa 37 paths khỏi candidate chỉ để PASS.

Phương án an toàn được khuyến nghị là bounded additive supplement theo đúng
lossless method đã accepted, không sửa bốn packages/two contracts đang bao phủ
629 originals. [Exact proposal](analysis-v2/remediation-proposal.json) và
[bundle inventory](analysis-v2/bundle-inventory.json) pin toàn bộ membership và
old hash/size, chưa tạo package, notice hay manifest triển khai.

1. Trình một scope amendment/disposition riêng: giữ năm whole bundles, 109
   members / 3.936.030 bytes. Không chỉ giữ 37 files bị flag vì inventories,
   clean metadata, failed attempts và empty outputs là một phần evidence graph.
2. Đề xuất đúng 37 diagnostic entry-point references và bốn clean top README
   references để đóng native-data/replay instructions: **41 references bổ sung**.
   G3 README đã nằm trong 37 nên không đếm hai lần. Sáu mươi tám members khác
   giữ live bytes. Nếu consumer audit tìm thấy một reader bắt buộc chưa được
   xử lý, dừng để có bounded amendment; con số 41 không có quyền tự tăng.
3. Package mỗi whole bundle một deterministic archive, độc lập namespace mới;
   publish package -> new provenance -> prepared references -> inclusion map,
   không hash cycle. Metadata mới phân biệt canonical original, archived review
   payload, stored package và reference. G3 current original 4.665 bytes được
   giữ exact; old manifest/archived README 4.664 bytes vẫn là historical view,
   không tái định nghĩa thành checksum của current original/reference.
4. Giữ default 629-member validator/pins nguyên vẹn; một supplemental fixed,
   independently pinned contract phải validate đủ 109 members, unsafe path/link,
   duplicate/truncation/expansion, checksum namespace và exact extraction. Nếu
   được approved và implemented, aggregate là 738 originals / 52.877.160 bytes,
   chín packages (một mỗi bundle), 56 references và 682 live originals unchanged.
5. Top READMEs phải chỉ dẫn extraction/coverage, không quảng cáo replay qa.py,
   integrate.py/handoff.py hay command receipts trên repository hiện tại. Active
   scripts/tests/.github/.agent prefix audit hiện không tìm exact native reader
   của năm roots (rg exit 1); điều này không chứng minh không có mọi dynamic
   reader. Trước promotion phải có consumer map gồm whole-bundle scripts,
   explicit metadata maps và historical outward targets. Không đổi native
   consumer contract âm thầm để làm PASS.
6. Review/accept scope và G3 revision disposition trước implementation; sau đó
   riêng grant tooling/rehearsal, independent review/acceptance và migration
   grant phù hợp. Không lấy grant read-only RCA làm quyền cho bất cứ bước đó.
   Old records/archives không đổi; new independent review bind đúng representation
   mới. Tác giả remediation không tự review hoặc human-accept.

Alternative nhỏ hơn chỉ hợp lệ nếu có quyết định subject boundary và proof
closure độc lập cho việc loại các historical families không thật sự cần thiết.
Không có proof/authority đó trong operation hiện tại. Recipe đang mở rộng closure
không phải yêu cầu cứ nhập mọi file trong repo; nhưng cũng không được bỏ broken
links/required evidence hay dùng archive làm wildcard để loại findings. Vì
COMMIT-A root là existing floor dependency và các GOV-CE roots đang được selected
review/docs link tới, automatic omission không phải phương án đủ điều kiện.

## 7. Tác động và gates phải thực hiện khi được cấp quyền sau này

- **629 originals và bốn packages hiện tại:** overlap với 37 paths bằng zero;
  15 references đã installed giữ nguyên. Baseline/hash preservation phải tiếp tục
  bảo vệ 614 live originals và mọi old archive. Không rebuild/re-pin package cũ.
- **Manifest/index:** manifest hiện tại tiếp tục là valid immutable description
  của subject đã FAIL; không sửa config hash/files/hash hoặc reuse nó để xác nhận
  notices mới. New representation/inclusion requires fresh independently pinned
  seed/envelope/manifest. Canonical index vẫn không được stage.
- **Review bindings:** bốn GOV-CE archives trực tiếp chứa 30 flagged subjects;
  71 whole-bundle subjects tổng cộng. COMMIT-A failure artifacts không là direct
  subjects của các retained archives đã scan, dù package hashes bảo toàn copy.
  Giữ all old record/archive bytes; full archived subject fallback vẫn phải PASS.
  References mới không nhận acceptance của originals. G3 discrepancy phải rõ ràng.
- **Historical metadata:** validate qua extracted originals; giữ thất bại và
  outward snapshots/Git/index/assertions theo namespace lịch sử. Không rehash
  notices vào inventories cũ. 101 matches không xóa một discrepancy đã biết.
- **Verification:** add synthetic corruption/alias/traversal/link/expansion và
  extraction/consumer tests cho supplement; scoped typing/lint; kiểm tra cả
  fixed 629 và added 109, restore exact 738 và old packages byte-exact; preserve
  current compatibility checks/limitations (kể cả GOV-EP-004 historical CLI drift).
  New final selection phải đóng mọi dependency và artifact mới, gồm chính QA
  receipts bằng clean metadata/lossless raw streams để tránh lặp lỗi này.
- **Exact gates:** preparation, isolated fresh-bytecode preflight, aggregate
  retention, governance, complete cached và worktree modes, postflight trên cùng
  new manifest. Giữ raw/native và policy exits riêng, zero ineligible/errors là
  điều kiện admission. Long-path treatment phải được khai báo cho invocation
  phù hợp, không persistent config. Postflight/preservation chạy cả khi thất bại;
  mandatory stop/finite budget không bị bỏ. Pass cũ không cấp pass cho new subject.
- **Completion:** verified implementation -> independent migration review -> human
  acceptance -> separate Git grant nếu có. Không M3, Gate5, DB, remote/publication.

## Appendix — đủ 37 paths theo nhóm

Tên dưới mỗi prefix là canonical logical path suffix. `C` là CRLF-only;
`E` là EOF LF. Hash/size, original baseline, selection reason và incoming links
chi tiết nằm trong path-analysis; không cần in toàn bộ line ledger ở đây.

### docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/

| Suffix | Findings | Cause |
| --- | ---: | --- |
| `source/candidate-index-stat-diagnosis.json` | 2335 | C |
| `source/final-preservation.json` | 16 | C |
| `source/logs/01-governance.stdout.bin` | 23 | C |
| `source/logs/02-whitespace-worktree.command.json` | 11 | C |
| `source/logs/02-whitespace-worktree.stdout.bin` | 1655 | C |
| `source/logs/final-governance.tool-output.txt` | 33 | C |
| `source/preservation-after-a3-fail.json` | 12 | C |

### docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/

| Suffix | Findings | Cause |
| --- | ---: | --- |
| `README.md` | 1 | E |
| `manifest.json` | 43 | C |

### docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/

| Suffix | Findings | Cause |
| --- | ---: | --- |
| `baseline.json` | 2132 | C |
| `governance-attempts/01/result.json` | 14 | C |
| `governance-attempts/01/stdout.txt` | 358 | C |
| `governance-timeout120.json` | 14 | C |
| `governance.json` | 14 | C |
| `governance.stdout.txt` | 358 | C |
| `manifest.json` | 84 | C |
| `qa-attempts/01.json` | 94 | C |
| `qa-attempts/02.json` | 114 | C |
| `qa-attempts/03.json` | 118 | C |
| `qa-initial-fail.json` | 92 | C |
| `qa-results.json` | 118 | C |
| `verification-summary.json` | 19 | C |

### docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/

| Suffix | Findings | Cause |
| --- | ---: | --- |
| `baseline.json` | 8296 | C |
| `governance-final-exit.json` | 1 | C |
| `governance-final.json` | 344 | C |
| `qa.initial.json` | 113 | C |
| `qa.json` | 106 | C |

### docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/

| Suffix | Findings | Cause |
| --- | ---: | --- |
| `baseline.json` | 8380 | C |
| `edits.json` | 152 | C |
| `governance-final-run.json` | 22 | C |
| `governance-final.json` | 351 | C |
| `governance-handoff-run.json` | 22 | C |
| `governance-handoff.json` | 351 | C |
| `qa.final.json` | 246 | C |
| `qa.preflight.json` | 204 | C |
| `qa.scope-fix.json` | 212 | C |
| `scenarios.json` | 257 | C |
