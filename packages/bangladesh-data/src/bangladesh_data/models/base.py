from pydantic import BaseModel, ConfigDict


class BangladeshModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, frozen=True)
