from pydantic import BaseModel,Field
from typing import Literal

class Character(BaseModel):
    canonical_name:str
    aliases: list[str] = Field(default_factory=list)
    role:str
    family_links:list[str] = Field(default_factory=list)



class Entity(BaseModel):
    source_term: str
    category: str
    context: str

class EpisodeExtraction(BaseModel):
    episode_no: int
    characters: list[Character]
    entities: list[Entity]
    summary: str
    cliffhanger: str

class EntityStrategy(BaseModel):
    source_term:str
    tier:Literal["LOCALIZE","ADAPT","ORIGINAL"]
    guideline:str

class StrategyPlan(BaseModel):
    target_culture:str
    tone_guide:str
    entity_strategies: list[EntityStrategy]


class LocalizedMapping(BaseModel):
    source_name: str
    localized_name: str
    item_type: Literal["character", "entity"]
    rationale: str


class LocalizationBatch(BaseModel):
    mappings: list[LocalizedMapping]


class VerificationVerdict(BaseModel):
    source_name: str
    localized_name: str
    status: Literal["LOCALIZED", "ORIGINAL", "MIXED", "INACCURATE"]
    issue: str = ""


class VerificationReport(BaseModel):
    verdicts: list[VerificationVerdict]




