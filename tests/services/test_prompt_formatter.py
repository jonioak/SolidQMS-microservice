import pytest
from app.services.prompt_formatter import PromptFormatterService


def test_pf01_format_prompt_succes():

    # Arrange
    formatter = PromptFormatterService()
    template = "Analyseer non-conformiteit {nc_naam} in afdeling {afdeling}."
    context = {"nc_naam": "Olielek", "afdeling": "Productie"}

    # Act
    resultaat = formatter.format_prompt(template, context)

    # Assert
    assert resultaat == "Analyseer non-conformiteit Olielek in afdeling Productie."


def test_pf02_format_prompt_mist_variabele_gooit_fout():

    # Arrange
    formatter = PromptFormatterService()
    template = "Analyseer non-conformiteit {nc_naam} voor klant {klant}."
    context = {"nc_naam": "Olielek"}  # 'klant' ontbreekt expres

    # Act & Assert
    with pytest.raises(KeyError) as fout:
        formatter.format_prompt(template, context)

    assert "klant" in str(fout.value)


def test_pf03_format_prompt_leeg_template():

    # Arrange
    formatter = PromptFormatterService()

    # Act
    resultaat = formatter.format_prompt("", {"test": "waarde"})

    # Assert
    assert resultaat == ""


def test_pf04_get_template_variables():

    # Arrange
    formatter = PromptFormatterService()
    template = "Klant: {klant}. Probleem: {nc_naam}."

    # Act
    variabelen = formatter.get_template_variables(template)

    # Assert
    assert set(variabelen) == {"klant", "nc_naam"}
    assert len(variabelen) == 2
