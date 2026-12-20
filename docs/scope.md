# Project Scope and Prioritized Backlog

## 1. Scope Rule

Mọi tính năng được triển khai trong Đồ án 1 phải trực tiếp hỗ trợ
ít nhất một trong các mục tiêu sau:

- AI/CV lifecycle management
- Modularity
- Domain extensibility
- Traceability / provenance
- Human-in-the-Loop
- Evaluation / quality control
- Reproducibility

Nếu một tính năng không hỗ trợ rõ ràng cho các mục tiêu trên,
tính năng đó không thuộc P0 của Đồ án 1.

P0 tuân theo nguyên tắc:

```text
one Workflow = one end-to-end lifecycle attempt
```

Terminal Workflow không được reopen. Một lifecycle attempt mới
phải sử dụng Workflow mới.

---

## 2. Non-Goals

Đồ án 1 không nhằm:

- Phát triển một Computer Vision model mới như đóng góp nghiên cứu.
- Nghiên cứu Active Learning.
- Nghiên cứu Domain Adaptation.
- Tối ưu annotation budget.
- Nghiên cứu uncertainty-based sample selection.
- Xây dựng Multi-Agent architecture.
- Xây dựng MCP-based architecture.
- Xây dựng distributed microservices architecture.
- Triển khai Kubernetes.
- Xây dựng production-scale cloud infrastructure.
- Xây dựng giao diện ở mức sản phẩm thương mại.
- Tự động retrain sau `GATE_FAILED`.
- Cho phép nhiều Training Run hoặc Evaluation Run trong cùng một
  P0 Workflow.
- Reopen terminal Workflow.
- Multi-reviewer voting hoặc review escalation trong P0.

Các nội dung trên chỉ được xem xét trong future work nếu có
requirement hoặc research question phù hợp.

---

## 3. MUST — P0

Các capability bắt buộc để Đồ án 1 được xem là hoàn thành.

### Core Lifecycle

- Dataset management
- Dataset versioning và historical immutability
- Explicit source và evaluation Dataset Version pinning
- One Workflow per lifecycle attempt
- Coarse-grained Workflow state management
- Exact lifecycle context pinning trước execution
- Domain Validation lifecycle evidence
- Optional Preprocessing lifecycle tracking
- Training Run management
- Model Version registration
- Evaluation Run management
- Evaluation Result persistence
- Versioned Quality Gate Policy
- Quality Gate Result và enforcement
- Human Review Task
- Human Review Decision
- Audit trail
- Provenance / lineage

### Workflow Outcomes

P0 phải phân biệt tối thiểu:

- `CREATED`
- `IN_PROGRESS`
- `WAITING_FOR_REVIEW`
- `VALIDATION_FAILED`
- `GATE_FAILED`
- `APPROVED`
- `REJECTED`
- `FAILED`

Các terminal states không được reopen.

### Domain Extensibility

- Capability-oriented Domain Plugin contract
- Plugin registration / validation / exact-version resolution
- Plugin Registry
- Một domain plugin thực tế
- Một plugin hoặc domain scenario thứ hai để kiểm chứng extensibility
- Contract tests cho Domain Plugin
- Không hard-code concrete domain implementation vào Core

### Validation

- End-to-end happy path
- Domain Validation rejection path
- Training failure path
- Evaluation failure path
- Quality Gate FAIL path
- Quality Gate technical failure path
- Human approval path
- Human rejection path
- Review Decision persistence failure path
- Terminal Workflow → new Workflow attempt path
- Domain extension path
- Unit tests
- Integration tests
- End-to-end tests
- Reproducible demo

### Provenance

P0 phải chứng minh truy nguyên được các relationship cần thiết qua:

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

### Documentation

- Project Charter
- Requirements
- Use Cases
- Architecture documentation
- Domain Contract documentation
- Plugin Registry design
- Lifecycle Data Model
- Workflow State Model
- Architecture Decision Records
- Testing documentation
- Demo instructions
- Technical report

---

## 4. SHOULD — P1

Các capability có giá trị nhưng không được phép làm chậm P0.

- Minimal Human-in-the-Loop dashboard
- Improved observability
- Workflow visualization
- Better developer tooling
- Additional demo/report visualization
- Additional architecture tests
- UI/UX improvements
- Richer provenance visualization

P1 chỉ được triển khai khi P0 liên quan đã hoạt động ổn định.

---

## 5. COULD — P2 / Future

Không triển khai trước khi P0 hoàn chỉnh.

- LLM-assisted workflow features
- Agentic orchestration
- Active Learning
- Domain Adaptation
- Uncertainty-aware sample selection
- Annotation-budget optimization
- Advanced monitoring
- Distributed workers
- Message queues
- Microservices
- Kubernetes
- Multi-Agent architecture
- MCP integration
- Automatic retraining / advanced recovery
- Multiple Training Runs inside one Workflow
- Multiple Evaluation Runs inside one Workflow
- Multi-reviewer voting / review escalation

---

## 6. Scope Change Rule

Một feature mới không được thêm trực tiếp vào implementation.

Trước tiên phải xác định:

1. Feature giải quyết requirement nào?
2. Feature thuộc MUST, SHOULD hay COULD?
3. Feature thuộc Core hay domain-specific logic?
4. Feature có làm thay đổi architecture hoặc public contract không?
5. Feature có làm thay đổi lifecycle invariant hoặc provenance không?
6. Feature có cần ADR mới không?

Nếu không chứng minh được feature cần thiết cho P0,
feature được đưa vào future backlog.

---

## 7. Phase 0 Exit Criteria

Phase 0 chỉ hoàn thành khi:

- [x] Project objective được xác định.
- [x] Problem statement được xác định.
- [x] Scope được xác định.
- [x] Success criteria được xác định.
- [x] Out-of-scope / non-goals được xác định.
- [x] Initial architectural direction được xác định.
- [x] Modular monolith decision được ghi bằng ADR.
- [x] MUST / SHOULD / COULD backlog được xác định.
- [x] Initial project checkpoint được commit vào Git.
