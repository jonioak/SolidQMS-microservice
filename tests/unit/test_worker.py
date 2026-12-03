import asyncio
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from app.interfaces.ai_provider import AIResponse
from app.models.prompt import PromptTemplate
from app.models.task import Task
from app.services.ai_client import MockAIProvider
from app.services.worker import TaskProcessor


def test_w00_process_task_taak_bestaat_niet():
    # Arrange
    task_repo = MagicMock()
    task_repo.get_by_id.return_value = None

    prompt_repo = MagicMock()
    ai_provider = MagicMock()
    processor = TaskProcessor(task_repo, prompt_repo, ai_provider)

    # Act
    asyncio.run(processor.process_task(uuid4()))

    # Assert
    task_repo.update_status.assert_not_called()
    prompt_repo.get_active_by_type.assert_not_called()
    ai_provider.generate_response.assert_not_called()


def test_w01_process_task_succespad():
    # Arrange
    taak = Task(
        id=uuid4(),
        tenant_id="test_tenant",
        task_type="D2",
        status="pending",
        input_context={"nc_excerpt": "Olielek in productie"},
    )
    prompt = PromptTemplate(
        id=uuid4(),
        task_type="D2",
        prompt_text="Analyseer {nc_excerpt}",
        version=2,
        is_active=True,
    )

    task_repo = MagicMock()
    task_repo.get_by_id.return_value = taak

    prompt_repo = MagicMock()
    prompt_repo.get_active_by_type.return_value = prompt

    ai_provider = MockAIProvider(mock_output="8D analyse resultaat")
    processor = TaskProcessor(task_repo, prompt_repo, ai_provider)

    # Act
    asyncio.run(processor.process_task(taak.id))

    # Assert
    task_repo.update_status.assert_called_once()
    aangeroepen_id, update_data = task_repo.update_status.call_args[0]
    assert aangeroepen_id == taak.id
    assert update_data.status == "completed"
    assert update_data.output_text == "8D analyse resultaat"
    assert update_data.used_prompt == "Analyseer Olielek in productie"
    assert update_data.prompt_version == 2
    assert update_data.completed_at is not None


def test_w02_process_task_geen_actieve_prompt():
    # Arrange
    taak = Task(
        id=uuid4(),
        tenant_id="test_tenant",
        task_type="ONBEKEND",
        status="pending",
        input_context={},
    )

    task_repo = MagicMock()
    task_repo.get_by_id.return_value = taak

    prompt_repo = MagicMock()
    prompt_repo.get_active_by_type.return_value = None

    ai_provider = MagicMock()
    processor = TaskProcessor(task_repo, prompt_repo, ai_provider)

    # Act
    asyncio.run(processor.process_task(taak.id))

    # Assert
    task_repo.update_status.assert_called_once()
    _, update_data = task_repo.update_status.call_args[0]
    assert update_data.status == "failed"
    assert "Geen actieve prompt gevonden" in update_data.error_message
    ai_provider.generate_response.assert_not_called()


def test_w03_process_task_ontbrekende_variabele_in_context():
    # Arrange
    taak = Task(
        id=uuid4(),
        tenant_id="test_tenant",
        task_type="D2",
        status="pending",
        input_context={},  # mist 'nc_excerpt'
    )
    prompt = PromptTemplate(
        id=uuid4(),
        task_type="D2",
        prompt_text="Analyseer {nc_excerpt}",
        version=1,
        is_active=True,
    )

    task_repo = MagicMock()
    task_repo.get_by_id.return_value = taak

    prompt_repo = MagicMock()
    prompt_repo.get_active_by_type.return_value = prompt

    ai_provider = MagicMock()
    processor = TaskProcessor(task_repo, prompt_repo, ai_provider)

    # Act
    asyncio.run(processor.process_task(taak.id))

    # Assert
    task_repo.update_status.assert_called_once()
    _, update_data = task_repo.update_status.call_args[0]
    assert update_data.status == "failed"
    assert "Ontbrekende variabele in input_context" in update_data.error_message
    ai_provider.generate_response.assert_not_called()


def test_w04_process_task_ai_provider_geeft_failed():
    # Arrange
    taak = Task(
        id=uuid4(),
        tenant_id="test_tenant",
        task_type="D2",
        status="pending",
        input_context={"nc_excerpt": "Olielek"},
    )
    prompt = PromptTemplate(
        id=uuid4(),
        task_type="D2",
        prompt_text="Analyseer {nc_excerpt}",
        version=1,
        is_active=True,
    )

    task_repo = MagicMock()
    task_repo.get_by_id.return_value = taak

    prompt_repo = MagicMock()
    prompt_repo.get_active_by_type.return_value = prompt

    ai_provider = MagicMock()
    ai_provider.generate_response = AsyncMock(
        return_value=AIResponse(status="failed", error_message="Anthropic API timeout")
    )
    processor = TaskProcessor(task_repo, prompt_repo, ai_provider)

    # Act
    asyncio.run(processor.process_task(taak.id))

    # Assert
    task_repo.update_status.assert_called_once()
    _, update_data = task_repo.update_status.call_args[0]
    assert update_data.status == "failed"
    assert update_data.error_message == "Anthropic API timeout"


def test_w05_process_task_ai_provider_gooit_exception():
    # Arrange
    taak = Task(
        id=uuid4(),
        tenant_id="test_tenant",
        task_type="D2",
        status="pending",
        input_context={"nc_excerpt": "Olielek"},
    )
    prompt = PromptTemplate(
        id=uuid4(),
        task_type="D2",
        prompt_text="Analyseer {nc_excerpt}",
        version=1,
        is_active=True,
    )

    task_repo = MagicMock()
    task_repo.get_by_id.return_value = taak

    prompt_repo = MagicMock()
    prompt_repo.get_active_by_type.return_value = prompt

    ai_provider = MagicMock()
    ai_provider.generate_response = AsyncMock(side_effect=RuntimeError("Netwerkfout"))
    processor = TaskProcessor(task_repo, prompt_repo, ai_provider)

    # Act
    asyncio.run(processor.process_task(taak.id))

    # Assert
    task_repo.update_status.assert_called_once()
    _, update_data = task_repo.update_status.call_args[0]
    assert update_data.status == "failed"
    assert "Netwerkfout" in update_data.error_message
