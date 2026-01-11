from fastapi import APIRouter, Request

router = APIRouter(tags=["catalog"])

@router.get("/catalog")
async def get_catalog(request: Request):
    registry = request.app.state.registry  # dict[str, Action]

    domains = {}
    for full_name, action in registry.items():
        spec = action.spec
        domains.setdefault(spec.domain, [])
        domains[spec.domain].append({
            "action": spec.full_name,
            "name": spec.name,
            "description": spec.description,
            "required_params": [{"name": p.name, "description": p.description} for p in spec.required_params],
            "optional_params": [{"name": p.name, "description": p.description} for p in spec.optional_params],
        })

    return {"domains": domains}
