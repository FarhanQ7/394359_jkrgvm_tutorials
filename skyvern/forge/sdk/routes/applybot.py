from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from skyvern.forge import app
from skyvern.schemas.applybot import ApplicationRunRequest
from skyvern.forge.sdk.schemas.tasks import Task, TaskRequest
from skyvern.forge.sdk.routes.routers import base_router
from skyvern.services import task_v1_service
from skyvern.schemas.runs import RunEngine
from skyvern.forge.sdk.schemas.organizations import Organization
from sqlalchemy import select
from skyvern.forge.sdk.db.models import OrganizationModel

@base_router.post("/applybot/run", response_model=Task, tags=["ApplyBot"])
async def run_applybot_task(
    request: Request,
    background_tasks: BackgroundTasks,
    run_request: ApplicationRunRequest,
):
    """
    Start a Skyvern task for ApplyBot job application.
    This is a specialized wrapper around the generic CreateTask -> run task flow.
    """
    
    navigation_payload = run_request.model_dump(mode='json')
    
    # helper to find a valid organization
    org_schema = None
    try:
        async with app.DATABASE.Session() as session:
            result = await session.execute(select(OrganizationModel))
            org_model = result.scalars().first()
            if org_model:
                # Convert SQLAlchemy model to Pydantic schema
                # Assuming Organization schema fields match Model fields or close enough
                # However, Organization schema definition might be strict.
                # Let's try direct validation or construction
                org_schema = Organization.model_validate(org_model)
    except Exception as e:
        print(f"Error finding org: {e}")
        pass

    if not org_schema:
        # Fallback (though run_task requires valid org)
        raise HTTPException(status_code=500, detail="No organization found to run task")

    task_request = TaskRequest(
        url=str(run_request.job_url),
        title=f"ApplyBot Run: {run_request.applybot_application_id}",
        navigation_goal="Apply to the job using the provided candidate profile and assets.",
        navigation_payload=navigation_payload,
        webhook_callback_url=str(run_request.webhook_callback_url) if run_request.webhook_callback_url else None,
        max_steps_per_run=run_request.policies.max_retries_per_step * 10,
        data_extraction_goal=None,
    )

    # Use the service to run the task (creates task, run, and triggers executor)
    task = await task_v1_service.run_task(
        task=task_request,
        organization=org_schema,
        engine=RunEngine.skyvern_v1,
        request=request,
        background_tasks=background_tasks,
    )
    
    return task

