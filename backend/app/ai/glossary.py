"""Short, general-education definitions. These are NOT from the user's documents and are always labelled that way."""
import re

GLOSSARY = {
    "hemoglobin": ("Hemoglobin", "A protein in red blood cells that carries oxygen around the body. Reports usually print a reference range to compare against."),
    "haemoglobin": ("Hemoglobin", "A protein in red blood cells that carries oxygen around the body. Reports usually print a reference range to compare against."),
    "wbc": ("WBC (white blood cells)", "White blood cells are part of the immune system. A WBC count measures how many are in a sample of blood."),
    "platelet": ("Platelets", "Small blood cell fragments that help blood clot."),
    "rbc": ("RBC (red blood cells)", "Red blood cells carry oxygen. An RBC count measures how many are in a sample of blood."),
    "hematocrit": ("Hematocrit", "The percentage of blood volume made up of red blood cells."),
    "creatinine": ("Creatinine", "A waste product from muscles that the kidneys filter out. Labs measure it in blood."),
    "cholesterol": ("Cholesterol", "A fatty substance in the blood. Lipid profiles report several kinds, such as total, LDL and HDL."),
    "triglyceride": ("Triglycerides", "A type of fat found in the blood, reported on lipid profiles."),
    "glucose": ("Glucose", "Blood sugar, the main sugar the body uses for energy."),
    "hba1c": ("HbA1c", "A measure of average blood sugar over roughly the past two to three months."),
    "tsh": ("TSH", "Thyroid-stimulating hormone, made by the pituitary gland, which signals the thyroid gland. Often reported on thyroid profiles."),
    "bilirubin": ("Bilirubin", "A yellow substance made when red blood cells break down. The liver processes it."),
    "sgpt": ("SGPT / ALT", "An enzyme found mainly in the liver. It is measured in liver function tests."),
    "alt": ("SGPT / ALT", "An enzyme found mainly in the liver. It is measured in liver function tests."),
    "sgot": ("SGOT / AST", "An enzyme found in the liver and other tissues. It is measured in liver function tests."),
    "ast": ("SGOT / AST", "An enzyme found in the liver and other tissues. It is measured in liver function tests."),
}


def lookup(text: str) -> list[tuple[str, str]]:
    """Terms from the glossary that appear in `text` (deduplicated)."""
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    seen, out = set(), []
    for key, (name, meaning) in GLOSSARY.items():
        if key in words and name not in seen:
            seen.add(name)
            out.append((name, meaning))
    return out
