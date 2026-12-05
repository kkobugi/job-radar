from dataclasses import dataclass, field, asdict


@dataclass
class Job:
    id: str                      # "<source>:<원본 id>" — 전역 고유키
    source: str
    title: str
    company: str
    url: str
    location: str = ""
    career: str = ""
    employment: str = ""
    salary: str = ""
    posted_at: str = ""          # YYYY-MM-DD
    deadline: str = ""           # YYYY-MM-DD, 상시채용이면 ""
    tags: list[str] = field(default_factory=list)
    via: str = "api"             # "api" | "mail" (알림 메일에서 수집)

    def to_dict(self) -> dict:
        return asdict(self)
