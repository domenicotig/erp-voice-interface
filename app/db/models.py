import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Text, ForeignKey, Integer, Boolean, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass
#Ping usata coome prova iniziale
class Ping(Base):
    __tablename__ = "ping"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    value: Mapped[str] = mapped_column(String(50))


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # stato conversazionale (slot, fase, domain/action, assist_mode…)
    state: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    role: Mapped[str] = mapped_column(String(20))  # user | assistant | system
    content: Mapped[str] = mapped_column(Text)
    meta: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class LLMCall(Base):
    __tablename__ = "llm_calls"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    provider: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(100))
    purpose: Mapped[str] = mapped_column(String(50))  # route_domain | route_action | extract | repair | summarize

    prompt: Mapped[dict] = mapped_column(JSONB)
    raw_response: Mapped[str] = mapped_column(Text)
    parsed: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ok: Mapped[bool] = mapped_column(default=True)


class ActionRun(Base):
    __tablename__ = "action_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    domain: Mapped[str] = mapped_column(String(50))
    action: Mapped[str] = mapped_column(String(100))

    params: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(30))  # pending | success | failed
    result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

#config delle azioni + hints dei parametri
class ActionConfig(Base):
    __tablename__ = "action_configs"

    # chiave canonica dell’azione: "projects.create"
    action_name: Mapped[str] = mapped_column(String(150), primary_key=True)

    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # blacklist + regole per filtri (json)
    # esempio:
    # {
    #   "_global": ["nuovo progetto", "progetto"],
    #   "name": ["nuovo progetto"],
    #   "_require_in_text": ["name"]
    # }
    generic_param_values: Mapped[dict] = mapped_column(JSONB, default=dict)

class ParamHint(Base):
    __tablename__ = "param_hints"
    __table_args__ = (UniqueConstraint("action_name", "param_name", "hint_type", "value", name="uq_param_hint"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    action_name: Mapped[str] = mapped_column(String(150), index=True)
    param_name: Mapped[str] = mapped_column(String(100))

    hint_type: Mapped[str] = mapped_column(String(30))  # keyword|prefix|regex
    value: Mapped[str] = mapped_column(Text)

    weight: Mapped[int] = mapped_column(Integer, default=1)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

'''class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)

class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Stato conversazionale (azione selezionata, slot raccolti, step attuale, ecc.)
    state: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Riassunto conversazione (per contesti lunghi)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    messages: Mapped[list["Message"]] = relationship(back_populates="conversation", cascade="all, delete-orphan")
    llm_calls: Mapped[list["LLMCall"]] = relationship(back_populates="conversation", cascade="all, delete-orphan")
    action_runs: Mapped[list["ActionRun"]] = relationship(back_populates="conversation", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("conversations.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    role: Mapped[str] = mapped_column(String(20))  # user | assistant | system
    content: Mapped[str] = mapped_column(Text)

    # Metadati utili: intent, action, confidenza, ecc.
    meta: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")

class LLMCall(Base):
    __tablename__ = "llm_calls"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("conversations.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    provider: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(100))

    purpose: Mapped[str] = mapped_column(String(50))  # interpret | extract | repair | summarize
    prompt: Mapped[dict] = mapped_column(JSONB)
    raw_response: Mapped[str] = mapped_column(Text)
    parsed: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ok: Mapped[bool] = mapped_column(Integer)  # 0/1

    conversation: Mapped["Conversation"] = relationship(back_populates="llm_calls")

class ActionRun(Base):
    __tablename__ = "action_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("conversations.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    action: Mapped[str] = mapped_column(String(100))
    params: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(30))  # pending | success | failed
    result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="action_runs")

class Domain(Base):
    __tablename__ = "domains"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    key: Mapped[str] = mapped_column(String(50), unique=True)      # es: "projects", "inventory"
    name: Mapped[str] = mapped_column(String(100))                 # es: "Progetti", "Magazzino"
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    actions: Mapped[list["ActionDefinition"]] = relationship(back_populates="domain")

class ActionDefinition(Base):
    __tablename__ = "action_definitions"
    __table_args__ = (UniqueConstraint("domain_id", "key", name="uq_action_domain_key"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("domains.id"), index=True)

    key: Mapped[str] = mapped_column(String(100))                  # es: "create", "tasks.add"
    action_name: Mapped[str] = mapped_column(String(150), unique=True)  # es: "projects.create"
    description: Mapped[str] = mapped_column(Text)

    # schema parametri "dichiarativo" usato per prompt e validazione
    required_params: Mapped[dict] = mapped_column(JSONB, default=dict)  # {"name": "Nome progetto"}
    optional_params: Mapped[dict] = mapped_column(JSONB, default=dict)

    # hints anti-hallucination
    generic_param_values: Mapped[dict] = mapped_column(JSONB, default=dict)
    # esempio:
    # {
    #   "_global": ["nuovo progetto", "progetto", "new project"],
    #   "name": ["nuovo progetto", "progetto"]
    # }

    examples: Mapped[list] = mapped_column(JSONB, default=list)
    # esempio: [{"user":"Crea progetto \"Sito\"", "json":{"action":"projects.create","parameters":{"name":"Sito"}}}]

    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    domain: Mapped["Domain"] = relationship(back_populates="actions")
    param_hints: Mapped[list["ActionParamHint"]] = relationship(back_populates="action", cascade="all, delete-orphan")

class ActionParamHint(Base):
    __tablename__ = "action_param_hints"
    __table_args__ = (UniqueConstraint("action_id", "param_name", "hint_type", "value", name="uq_param_hint"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    action_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("action_definitions.id"), index=True)

    param_name: Mapped[str] = mapped_column(String(100))  # es: "name", "project_id"
    hint_type: Mapped[str] = mapped_column(String(30))    # "prefix" | "keyword" | "regex"
    value: Mapped[str] = mapped_column(Text)              # es: "chiamalo", "nome", "progetto", r"progetto\s+(\d+)"

    weight: Mapped[int] = mapped_column(Integer, default=1) # priorità / importanza
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    action: Mapped["ActionDefinition"] = relationship(back_populates="param_hints")

class PromptTemplate(Base):
    __tablename__ = "prompt_templates"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_prompt_name_version"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(50))     # "interpret", "repair_json", "extract"
    version: Mapped[int] = mapped_column(Integer)     # 1,2,3...
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # contenuto template: puoi usare placeholder tipo {ACTIONS}, {RULES}, {USER_TEXT}
    template: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)'''