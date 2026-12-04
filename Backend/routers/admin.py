from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.dependencies import require_role
from models.user import User
from services.migration_rules import get_migration_rules


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)

_DEFAULT_RULE_TYPES = [
    "TINYINT",
    "TINYINT(1)",
    "SMALLINT",
    "MEDIUMINT",
    "INT",
    "BIGINT",
    "DECIMAL",
    "FLOAT",
    "DOUBLE",
    "VARCHAR",
    "CHAR",
    "TEXT",
    "MEDIUMTEXT",
    "LONGTEXT",
    "BLOB",
    "DATE",
    "DATETIME",
    "TIMESTAMP",
    "TIME",
    "YEAR",
    "JSON",
    "ENUM",
    "SET",
    "BIT",
]

_ADMIN_RULE_OVERRIDES: dict[str, dict[str, str]] = {}


class MappingRuleUpdateRequest(BaseModel):
    target_type: str = Field(min_length=1, max_length=64)
    rules: str = Field(min_length=1, max_length=128)


@router.get("/rules")
def list_mapping_rules(
    _: User = Depends(require_role("ADMIN")),
):
    items = []
    for source_type in _DEFAULT_RULE_TYPES:
        if source_type in _ADMIN_RULE_OVERRIDES:
            override = _ADMIN_RULE_OVERRIDES[source_type]
            items.append(
                {
                    "source_type": source_type,
                    "target_type": override["target_type"],
                    "rules": override["rules"],
                    "customized": True,
                }
            )
        else:
            rule = get_migration_rules(source_type)
            items.append(
                {
                    "source_type": source_type,
                    "target_type": rule["target_type"],
                    "rules": rule["rules"],
                    "customized": False,
                }
            )
    return {"rules": items}


@router.put("/rules/{source_type}")
def update_mapping_rule(
    source_type: str,
    request: MappingRuleUpdateRequest,
    _: User = Depends(require_role("ADMIN")),
):
    normalized = source_type.strip().upper()
    if not normalized:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source type cannot be empty.",
        )

    _ADMIN_RULE_OVERRIDES[normalized] = {
        "target_type": request.target_type.strip().upper(),
        "rules": request.rules.strip().upper(),
    }
    return {
        "source_type": normalized,
        **_ADMIN_RULE_OVERRIDES[normalized],
        "customized": True,
    }
