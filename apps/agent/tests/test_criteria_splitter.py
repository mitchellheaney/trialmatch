import pytest

from trialmatch_agent.criteria_splitter import split_criteria
from trialmatch_agent.models import Criterion, CriterionType

INC = CriterionType.INCLUSION
EXC = CriterionType.EXCLUSION
UNK = CriterionType.UNKNOWN

# Samples are trimmed from real ClinicalTrials.gov eligibility text (NCT IDs
# noted) unless the case does not occur in the live index.
CASES = [
    pytest.param(
        # NCT07563998
        "Inclusion Criteria:\n\n"
        "* Age 18 years or older\n"
        "* Presentation with symptoms suggestive of acute coronary syndrome\n\n"
        "Exclusion Criteria:\n\n"
        "* ST-segment elevation on prehospital electrocardiogram\n"
        "* Prior inclusion in the study within 30 days",
        [
            (INC, "Age 18 years or older"),
            (INC, "Presentation with symptoms suggestive of acute coronary syndrome"),
            (EXC, "ST-segment elevation on prehospital electrocardiogram"),
            (EXC, "Prior inclusion in the study within 30 days"),
        ],
        id="both-headings-index-runs-across-sections",
    ),
    pytest.param(
        # NCT07288320
        "Key Inclusion Criteria:\n\n"
        "* Participant has a primary diagnosis of bipolar I disorder.\n\n"
        "Key Exclusion Criteria:\n\n"
        "* Any unstable or poorly controlled medical condition",
        [
            (INC, "Participant has a primary diagnosis of bipolar I disorder."),
            (
                EXC,
                "Any unstable or poorly controlled medical condition",
            ),
        ],
        id="key-qualified-headings",
    ),
    pytest.param(
        # NCT00004577
        "* INCLUSION CRITERIA:\n"
        "* 18 years of age and older\n"
        "* in good general health\n\n"
        "EXCLUSION CRITERIA:\n\n"
        "A subject will be excluded if he/she:\n\n"
        "1. has claustrophobia;\n"
        "2. cannot lie comfortably for up to 120 minutes;",
        [
            (INC, "18 years of age and older"),
            (INC, "in good general health"),
            (EXC, "A subject will be excluded if he/she:"),
            (EXC, "has claustrophobia;"),
            (EXC, "cannot lie comfortably for up to 120 minutes;"),
        ],
        id="uppercase-and-bulleted-headings-numbered-list",
    ),
    pytest.param(
        # NCT07873060
        "\\*\\*Inclusion Criteria:\\*\\*\n\n"
        "* Aged 11 to 19 years\n"
        "* Meeting the DSM-5 criteria for MDD",
        [
            (INC, "Aged 11 to 19 years"),
            (INC, "Meeting the DSM-5 criteria for MDD"),
        ],
        id="escaped-bold-heading",
    ),
    pytest.param(
        # NCT07595003
        "Inclusion Criteria:\n\n"
        "1. Males and females aged 18-70 years.\n\n"
        "Non-inclusion Criteria:\n\n"
        "1. Gastric or duodenal ulcer in the acute stage.",
        [
            (INC, "Males and females aged 18-70 years."),
            (EXC, "Gastric or duodenal ulcer in the acute stage."),
        ],
        id="non-inclusion-heading-is-exclusion",
    ),
    pytest.param(
        # NCT05605704
        "Inclusion Criteria:\n\n"
        "* Patients over 18 years of age with:\n"
        "* diabetes.\n\n"
        "Exclusion Criteria:\n\n"
        "* Exclusion criteria: None.",
        [
            (INC, "Patients over 18 years of age with:"),
            (INC, "diabetes."),
            (EXC, "None."),
        ],
        id="text-on-the-heading-line-takes-the-new-type",
    ),
    pytest.param(
        # NCT00471978
        "DISEASE CHARACTERISTICS:\n\n"
        "* Patient:\n\n"
        "  * Newly diagnosed primary lung cancer\n\n"
        "PATIENT CHARACTERISTICS:\n\n"
        "* Not specified",
        [
            (UNK, "DISEASE CHARACTERISTICS:"),
            (UNK, "Patient: Newly diagnosed primary lung cancer"),
            (UNK, "PATIENT CHARACTERISTICS:"),
            (UNK, "Not specified"),
        ],
        id="no-headings-all-unknown",
    ),
    pytest.param(
        # NCT06291805
        "Group 1: wtATTR-CM patients\n\n"
        "Inclusion Criteria:\n\n"
        "* Informed oral and written consent\n\n"
        "Exclusion Criteria:\n\n"
        "* Myelomatosis",
        [
            (UNK, "Group 1: wtATTR-CM patients"),
            (INC, "Informed oral and written consent"),
            (EXC, "Myelomatosis"),
        ],
        id="preamble-before-first-heading-is-unknown",
    ),
    pytest.param(
        # NCT05870969
        "Inclusion Criteria:\n\n"
        "1. Age: 18 to 75 years old (including the cut-offs)\n"
        "2. Subjects must meet at least one of the following criteria.\n\n"
        "   1. Patients diagnosed with chronic hepatitis B\n"
        "   2. Patients diagnosed with hepatitis C\n"
        "3. Signed informed consent",
        [
            (INC, "Age: 18 to 75 years old (including the cut-offs)"),
            (
                INC,
                "Subjects must meet at least one of the following criteria. "
                "Patients diagnosed with chronic hepatitis B; "
                "Patients diagnosed with hepatitis C",
            ),
            (INC, "Signed informed consent"),
        ],
        id="nested-bullets-fold-into-parent",
    ),
    pytest.param(
        # Escaped markers from NCT07416201; the pandoc list separator from
        # NCT07917949.
        "Exclusion Criteria:\n\n"
        "1\\. Pregnant or breastfeeding.\n\n"
        "<!-- -->\n\n"
        "1. Persistent or active severe infection;\n"
        "2. Poorly controlled diabetes mellitus;",
        [
            (EXC, "Pregnant or breastfeeding."),
            (EXC, "Persistent or active severe infection;"),
            (EXC, "Poorly controlled diabetes mellitus;"),
        ],
        id="escaped-numbers-and-list-separator",
    ),
    pytest.param(
        # Not in the live index (CT.gov never hard-wraps); the format the
        # plan asks us to handle.
        "Inclusion Criteria:\n\n"
        "1) Histologically confirmed adenocarcinoma of the prostate\n"
        "with rising PSA on two consecutive measurements\n"
        "2) ECOG performance status 0-1",
        [
            (
                INC,
                "Histologically confirmed adenocarcinoma of the prostate "
                "with rising PSA on two consecutive measurements",
            ),
            (INC, "ECOG performance status 0-1"),
        ],
        id="wrapped-line-joins-its-criterion",
    ),
    pytest.param(
        # NCT07059104
        "Inclusion Criteria:\n\n"
        "Inclusion in Soreg and thereafter inclusion in either BRIMP or NKBC\n\n"
        "Exclusion Criteria:\n\n"
        "\\-",
        [(INC, "Inclusion in Soreg and thereafter inclusion in either BRIMP or NKBC")],
        id="prose-starting-with-inclusion-is-not-a-heading-empty-bullet-dropped",
    ),
    pytest.param(
        # NCT07367269
        "Inclusion Criteria:\n\n"
        "* Being 18 years of age or older\n\n"
        "Exclusion Criteria:\n\n"
        "* not meeting inclusion criteria",
        [
            (INC, "Being 18 years of age or older"),
            (EXC, "not meeting inclusion criteria"),
        ],
        id="bullet-naming-a-section-is-not-a-heading",
    ),
    pytest.param("", [], id="empty-text"),
    pytest.param("  \n\n\t\n", [], id="whitespace-only-text"),
]


@pytest.mark.parametrize(("eligibility_text", "expected"), CASES)
def test_split_criteria(
    eligibility_text: str, expected: list[tuple[CriterionType, str]]
) -> None:
    assert split_criteria(eligibility_text) == [
        Criterion(type=type_, index=index, text=text)
        for index, (type_, text) in enumerate(expected)
    ]
