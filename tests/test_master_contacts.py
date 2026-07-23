from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import pytest
import pytest_asyncio

from app.dependencies.services import get_master_contact_service
from app.models import Base


@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as db_session:
        yield db_session

    await engine.dispose()


@pytest.mark.asyncio
async def test_master_contacts_singleton_upsert(session: AsyncSession) -> None:
    service = get_master_contact_service(session)

    first = await service.upsert(
        name="Валерія",
        phone="+380501112233",
        address="Київ",
        instagram="https://instagram.com/demo",
        viber="+380501112233",
    )
    await session.commit()
    assert first.singleton_key == 1
    assert first.name == "Валерія"

    second = await service.upsert(
        name="Валерія",
        phone="+380671112233",
        address="Львів",
        instagram="https://instagram.com/updated",
        viber="+380671112233",
    )
    await session.commit()

    assert second.id == first.id
    loaded = await service.get()
    assert loaded.phone == "+380671112233"
    assert loaded.address == "Львів"
    assert "Валерія" in service.format_message(loaded)
    assert "Львів" in service.format_message(loaded)

    await service.update_name(name="Олена")
    await session.commit()
    assert (await service.get()).name == "Олена"
