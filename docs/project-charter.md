# Project Charter

## 1. Project Title

**Vietnamese:**  
Xây dựng Framework quản lý vòng đời AI cho các ứng dụng
thị giác máy tính có khả năng mở rộng theo miền

**English:**  
A Domain-Extensible AI Lifecycle Management Framework
for Computer Vision Applications

## 2. Problem Statement

Các ứng dụng Computer Vision thường bao gồm nhiều thành phần
trong vòng đời AI như quản lý dữ liệu, huấn luyện, đánh giá mô
hình, quản lý phiên bản, human review và theo dõi nguồn gốc của
các artifact.

Khi các thành phần này được xây dựng riêng cho từng ứng dụng,
lifecycle logic dễ bị phân mảnh và gắn chặt với logic đặc thù
của từng miền. Điều này làm giảm khả năng tái sử dụng, gây khó
khăn khi mở rộng sang miền mới và làm cho việc truy nguyên quan
hệ giữa dữ liệu, quá trình chạy, mô hình, kết quả đánh giá,
Quality Gate và quyết định của con người trở nên phức tạp.

Đồ án hướng đến việc giải quyết vấn đề này bằng cách tách các
năng lực quản lý vòng đời dùng chung khỏi logic đặc thù của
từng miền Computer Vision.

## 3. Objective

Thiết kế và xây dựng một framework quản lý vòng đời AI cho
các ứng dụng Computer Vision theo kiến trúc có khả năng mở rộng
theo miền.

Framework tách các năng lực lifecycle dùng chung vào Core
Framework và đóng gói logic đặc thù của từng miền thông qua
Domain Plugin với contract rõ ràng.

Mục tiêu của Đồ án 1 là chứng minh framework có thể vận hành
một lifecycle AI/CV end-to-end theo mô hình một Workflow cho
mỗi lifecycle attempt, hỗ trợ domain validation, optional
preprocessing, training, evaluation, Quality Gate, Human Review
và provenance, đồng thời cho phép tích hợp domain mới mà không
phải viết lại Core Framework.

## 4. Scope

Core Framework của Đồ án 1 tập trung vào các năng lực:

- Data and Dataset Management
- Dataset Versioning
- Domain Validation lifecycle evidence
- Optional Preprocessing lifecycle tracking
- Model Lifecycle Management
- Workflow Orchestration and State Management
- Evaluation and Quality Gate
- Versioned Quality Gate Policy management
- Human-in-the-Loop Review
- Audit and Provenance
- Domain Plugin Registration and Integration

Ít nhất một domain plugin thực tế sẽ được tích hợp để kiểm
chứng lifecycle end-to-end.

Một plugin hoặc domain scenario thứ hai sẽ được sử dụng để
kiểm chứng khả năng mở rộng của kiến trúc.

## 5. Core Principles

1. Core Framework không chứa logic đặc thù của một domain cụ thể.
2. Domain-specific logic được đóng gói thông qua Domain Plugin.
3. Domain Plugin giao tiếp với Core thông qua contract rõ ràng.
4. Một Workflow đại diện cho một end-to-end lifecycle attempt trong P0.
5. Workflow state được giữ coarse-grained; trạng thái chi tiết của
   training/evaluation thuộc về execution entity tương ứng.
6. Exact source Dataset Version, evaluation Dataset Version,
   Plugin Registration version và Quality Gate Policy version phải
   được pin trước khi Workflow bắt đầu thực thi. Source và
   evaluation Dataset Version có thể là cùng một version.
7. Domain validation rejection, Quality Gate failure và technical
   failure là các outcome khác nhau và không được nhập làm một.
8. Training hoàn thành không đồng nghĩa model được chấp nhận.
9. Quality Gate PASS không đồng nghĩa model được APPROVED.
10. Human Review phải tạo ra decision rõ ràng trước khi Workflow
    có thể đạt APPROVED hoặc REJECTED.
11. Các artifact, execution record, policy và decision quan trọng
    phải có identifier, version hoặc provenance phù hợp.
12. MVP ưu tiên modular monolith; chỉ tăng độ phức tạp hạ tầng khi
    có lý do kỹ thuật rõ ràng.

## 6. Success Criteria

Đồ án 1 được xem là đạt mục tiêu khi có thể cung cấp evidence
cho các tiêu chí sau:

### Lifecycle Correctness

Một Workflow AI/CV có thể chạy end-to-end theo state model và
transition đã định nghĩa.

Framework phân biệt đúng các outcome như:

- `VALIDATION_FAILED`
- `GATE_FAILED`
- `APPROVED`
- `REJECTED`
- `FAILED`

Terminal Workflow không bị reopen; một lifecycle attempt mới
được biểu diễn bằng một Workflow mới.

### Modularity

Core Framework và domain-specific implementation có boundary
và responsibility rõ ràng.

Core module không trực tiếp thao tác persistence nội bộ của
module khác, và Domain Plugin không trực tiếp thao tác Core
persistence hoặc Workflow state.

### Domain Extensibility

Một domain/plugin thứ hai có thể tích hợp thông qua Domain
Contract và Plugin Registry mà không cần viết lại lifecycle
logic của Core.

### Traceability

Có thể truy nguyên một Model Version và lifecycle attempt liên
quan về:

- Workflow;
- exact source Dataset Version;
- exact evaluation Dataset Version;
- Validation Result của source dataset;
- optional Preprocessing Operation và Prepared Data Artifact;
- Training Run;
- Evaluation Run và Evaluation Result;
- exact Quality Gate Policy và Quality Gate Result;
- Review Task và Review Decision khi có;
- exact Plugin Registration version.

### Human-in-the-Loop

Reviewer có thể inspect evidence của một PENDING Review Task và
đưa ra một trong hai quyết định P0:

- APPROVE
- REJECT

Workflow chỉ chuyển sang `APPROVED` hoặc `REJECTED` sau khi
Review Decision tương ứng được persist thành công.

### Evaluation Gate

Model không thể đi từ quá trình tạo model trực tiếp sang trạng
thái được chấp nhận mà bỏ qua Evaluation Result, Quality Gate
và Human Review.

Quality Gate PASS chỉ làm model đủ điều kiện để tạo Review Task;
PASS không tự động đồng nghĩa với approval.

### Reproducibility

Project có tài liệu, version-pinning information và cấu hình
cần thiết để có thể thiết lập môi trường, chạy test và thực hiện
demo theo quy trình được mô tả.

## 7. Minimum End-to-End Lifecycle

Lifecycle P0 tối thiểu được mô hình hóa theo hướng:

```text
Select / Register Source Dataset Version
→ Select / Register Evaluation Dataset Version
→ Create Workflow
→ Validate and pin exact lifecycle context
→ IN_PROGRESS
→ Domain Validation
→ Optional Preprocessing
→ Training Run
→ Model Version
→ Evaluation Run
→ Evaluation Result
→ Quality Gate
→ Review Task [PASS only]
→ Human Review
→ APPROVED / REJECTED
```

Các nhánh terminal quan trọng gồm:

```text
Domain Validation valid=false
→ VALIDATION_FAILED
```

```text
Quality Gate Result = FAIL
→ GATE_FAILED
```

```text
Technical lifecycle failure
→ FAILED
```

`VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED` và
`FAILED` là terminal states trong P0.

## 8. Minimum Traceability

Framework tối thiểu phải có khả năng tái dựng provenance liên
quan đến một lifecycle attempt theo cấu trúc khái niệm:

```text
Workflow
├── Source Dataset Version
├── Evaluation Dataset Version
├── Validation Result [source dataset]
├── Preprocessing Operation [optional, source dataset]
│   └── Prepared Data Artifact
├── Training Run
│   └── Model Version
│       └── Evaluation Run
│           └── Evaluation Result
│               └── Quality Gate Result
│                   └── Review Task [PASS only]
│                       └── Review Decision
├── Plugin Registration
└── Quality Gate Policy
```

Không bắt buộc mọi entity phải duplicate tất cả upstream IDs nếu
provenance có thể được derive nhất quán qua producer relationship.

## 9. Out of Scope for the Initial Release (P0)

Các nội dung sau không thuộc phạm vi triển khai của phiên bản P0 ban đầu:

- Nghiên cứu Active Learning
- Nghiên cứu Domain Adaptation
- Annotation-budget optimization
- Uncertainty-based sample selection research
- Phát triển một Computer Vision model mới như đóng góp nghiên cứu
- Multi-Agent architecture
- MCP-based architecture
- Distributed microservices architecture
- Kubernetes orchestration
- Production-scale cloud deployment
- Automatic retraining after `GATE_FAILED`
- Multiple Training Runs inside one P0 Workflow
- Multiple Evaluation Runs inside one P0 Workflow
- Reopening terminal Workflows
- Multi-reviewer voting or review escalation

Các nội dung này không được đưa vào P0 implementation của
Đồ án 1.

## 10. Current Architectural Direction

Kiến trúc hiện tại theo hướng:

```text
Human / API / UI
→ Workflow Orchestration
→ Core Framework Modules
→ Domain Contract
← Domain Plugins
```

Core Framework chịu trách nhiệm về lifecycle mechanism,
orchestration, persistence ownership, evaluation enforcement,
human review state và provenance.

Domain Contract xác định boundary rõ ràng giữa Core và
domain-specific implementation.

Domain Plugin chịu trách nhiệm về domain-specific validation,
preprocessing, training, evaluation computation và có thể cung
cấp Quality Gate policy definition/default phù hợp với domain.

Concrete Domain Plugin được đăng ký, validate và resolve qua
Plugin Registry thay vì được hard-code vào Core.

Đồ án 1 sử dụng modular monolith với logical module boundaries
rõ ràng. Thiết kế chi tiết được mô tả trong các tài liệu
architecture, domain contract, plugin registry, lifecycle data
model và workflow state model.

## 11. Future Direction

Sau Đồ án 1, framework có thể được sử dụng làm nền tảng cho
các nghiên cứu về intelligent adaptation, chẳng hạn Active
Learning hoặc Domain Adaptation.

Research question, dataset, phương pháp, baseline và novelty
claim của các giai đoạn sau chưa được khóa trong Đồ án 1.
Chúng chỉ được xác định sau literature review và validation
phù hợp.
