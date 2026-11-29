# MyJARVIS 预期数据库 ERD

本文记录 P2 目标数据库结构及其关键关系。实现优先级和状态语义以 [ADR-009](../adr/0009-general-domain-profile-and-task-granularity.md) 为准。

## 1. 核心执行链

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : "拥有 1 份通用画像"
    USERS ||--o{ PROFILE_FACTS : "拥有画像事实"
    USERS ||--o{ GOALS : "创建目标"
    USERS ||--o{ PLANS : "拥有计划"

    GOALS ||--o{ PLANS : "包含计划"
    PLANS ||--o{ PLAN_VERSIONS : "保存版本历史"
    PLANS ||--o{ MILESTONES : "包含结果点"
    PLANS ||--o{ TASKS : "包含任务"
    MILESTONES o|--o{ TASKS : "可选关联任务"

    TASKS ||--o{ TASK_DEPENDENCIES : "作为前置任务"
    TASKS ||--o{ TASK_DEPENDENCIES : "作为后续任务"

    PLANS ||--o{ CHECK_INS : "接收跟进"
    CHECK_INS ||--o{ TASK_UPDATES : "包含任务更新"
    TASKS ||--o{ TASK_UPDATES : "产生状态历史"

    PLANS ||--o{ PLAN_CHANGE_PROPOSALS : "提出变更"
    PLAN_VERSIONS ||--o{ PLAN_CHANGE_PROPOSALS : "作为变更基准"

    PLANS ||--o{ REVIEWS : "生成复盘"
    PLAN_VERSIONS ||--o{ REVIEWS : "被复盘引用"
    PLAN_VERSIONS o|--o{ PLAN_VERSIONS : "基于旧版本"

    USERS {
        uuid id PK
        string email UK
        string timezone
        string status
        timestamptz created_at
    }

    USER_PROFILES {
        uuid user_id PK,FK
        string headline
        text summary
        int revision
    }

    PROFILE_FACTS {
        uuid id PK
        uuid user_id FK
        string category
        string key
        jsonb value
        string status
        timestamptz valid_from
        timestamptz valid_until
    }

    GOALS {
        uuid id PK
        uuid user_id FK
        string domain
        string title
        text desired_outcome
        jsonb constraints
        jsonb context
        date start_date
        date deadline
        string status
    }

    PLANS {
        uuid id PK
        uuid user_id FK
        uuid goal_id FK
        string title
        string status
    }

    PLAN_VERSIONS {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        uuid base_version_id FK
        int version_number
        jsonb snapshot
        string change_type
        string created_by
        string status
        timestamptz confirmed_at
    }

    MILESTONES {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        string title
        text success_criteria
        int sequence
        date target_date
        timestamptz achieved_at
    }

    TASKS {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        uuid milestone_id FK
        string title
        text completion_criteria
        int estimated_minutes
        int progress
        string status
        timestamptz due_at
    }

    TASK_DEPENDENCIES {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        uuid predecessor_task_id FK
        uuid successor_task_id FK
        string dependency_type
    }

    CHECK_INS {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        timestamptz occurred_at
        int available_minutes
        text note
    }

    TASK_UPDATES {
        uuid id PK
        uuid check_in_id FK
        uuid task_id FK
        string reported_status
        int progress
        text note
    }

    PLAN_CHANGE_PROPOSALS {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        uuid base_version_id FK
        jsonb changes
        string risk_level
        string status
        timestamptz decided_at
    }

    REVIEWS {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        uuid plan_version_id FK
        date period_start
        date period_end
        string status
        jsonb content
    }
```

## 2. 画像洞察与支撑模块

```mermaid
erDiagram
    USERS ||--o{ PROFILE_INSIGHTS : "拥有候选洞察"
    USERS ||--o{ AUTH_SESSIONS : "拥有登录会话"
    USERS ||--o{ CONVERSATIONS : "拥有会话"
    USERS ||--o{ AGENT_RUNS : "发起 Agent 运行"
    USERS ||--o{ NOTIFICATION_ENDPOINTS : "注册通知端点"

    PROFILE_INSIGHTS ||--o{ INSIGHT_EVIDENCE : "具有证据"
    PROFILE_INSIGHTS o|--o| PROFILE_FACTS : "用户确认后形成事实"
    REVIEWS ||--o{ PROFILE_INSIGHTS : "触发候选洞察"

    CONVERSATIONS ||--o{ MESSAGES : "包含消息"
    CONVERSATIONS ||--o{ AGENT_RUNS : "发起运行"
    AGENT_RUNS ||--o{ TOOL_CALLS : "调用工具"

    MESSAGES ||--o{ SOURCES : "引用资料"
    TOOL_CALLS ||--o{ SOURCES : "引用资料"

    PLANS ||--o{ FOLLOW_UP_SCHEDULES : "配置跟进"
    FOLLOW_UP_SCHEDULES ||--o{ NOTIFICATION_JOBS : "生成通知任务"
    NOTIFICATION_JOBS ||--o{ DELIVERY_ATTEMPTS : "发生投递尝试"
    NOTIFICATION_ENDPOINTS ||--o{ DELIVERY_ATTEMPTS : "接收通知"

    PROFILE_INSIGHTS {
        uuid id PK
        uuid user_id FK
        uuid source_review_id FK
        uuid resulting_fact_id FK
        string dimension
        jsonb conclusion
        string scope
        int evidence_score
        jsonb scoring_details
        string status
        timestamptz expires_at
    }

    INSIGHT_EVIDENCE {
        uuid id PK
        uuid insight_id FK
        uuid user_id FK
        string evidence_type
        uuid evidence_id
        string direction
        jsonb evidence_snapshot
    }

    AUTH_SESSIONS {
        uuid id PK
        uuid user_id FK
        string refresh_token_hash
        timestamptz expires_at
        timestamptz revoked_at
    }

    CONVERSATIONS {
        uuid id PK
        uuid user_id FK
        uuid goal_id FK
        string title
    }

    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        uuid agent_run_id FK
        string role
        text content
    }

    AGENT_RUNS {
        uuid id PK
        uuid user_id FK
        uuid conversation_id FK
        string model
        string status
        timestamptz started_at
        timestamptz completed_at
    }

    TOOL_CALLS {
        uuid id PK
        uuid agent_run_id FK
        string tool_name
        jsonb arguments
        jsonb result
        string status
        string idempotency_key
    }

    SOURCES {
        uuid id PK
        uuid message_id FK
        uuid tool_call_id FK
        string title
        text url
        text quoted_excerpt
    }

    FOLLOW_UP_SCHEDULES {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        string cadence
        string timezone
        jsonb quiet_hours
        string status
        timestamptz next_due_at
    }

    NOTIFICATION_ENDPOINTS {
        uuid id PK
        uuid user_id FK
        string channel
        text endpoint
        string status
    }

    NOTIFICATION_JOBS {
        uuid id PK
        uuid schedule_id FK
        string idempotency_key
        string status
        timestamptz scheduled_at
    }

    DELIVERY_ATTEMPTS {
        uuid id PK
        uuid notification_job_id FK
        uuid endpoint_id FK
        string status
        int attempt_number
        timestamptz attempted_at
        text error_summary
    }
```

## 3. 必须由数据库或服务层保护的不变量

- 同一目标最多有一个 `ACTIVE` 或 `PAUSED` 计划。
- 同一计划最多有一个 `ACTIVE` 版本，版本号在同一计划内唯一。
- 当前版本由唯一 `ACTIVE` 版本确定，不额外保存重复指针。
- 同一用户同一画像事实 key 最多有一条当前有效 `CONFIRMED` 事实。
- 任务和里程碑的用户、计划归属通过组合外键保持一致。
- 任务依赖必须属于同一用户和计划，禁止自依赖，并在服务层禁止循环。
- 里程碑只通过 `achieved_at` 表达是否达到，没有未开始、进行中或取消状态。
- `Task.completion_criteria` 必填，`Task.estimated_minutes` 可为空。
- 每日重复活动通过多次 `CheckIn` 累积同一个持续任务的证据。
