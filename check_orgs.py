import asyncio
from skyvern.forge import app
from sqlalchemy import select
from skyvern.forge.sdk.db.models import OrganizationModel

async def list_orgs():
    await app.DATABASE.connect()
    async with app.DATABASE.Session() as session:
        result = await session.execute(select(OrganizationModel))
        orgs = result.scalars().all()
        print(f"Found {len(orgs)} organizations:")
        for org in orgs:
            print(f" - Name: {org.name}, ID: {org.organization_id}, API Key: {org.api_key}")

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(list_orgs())
