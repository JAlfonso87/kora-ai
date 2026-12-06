# Analysis and Validation Agent

## 1. Introduction

The Analysis and Validation Agent is a component of the Kora AI
agent service responsible for evaluating the integrity, sufficiency,
consistency, and nutritional suitability of results received from
other specialized agents.

The component combines deterministic validation, rule-based
evaluation, and Bayesian reasoning to identify restrictions,
contradictions, execution errors, and missing information before
received results are used by subsequent processing stages.

It also provides a structured result handling mechanism that
classifies the operational usability of each evaluated result
and communicates the actions required to address unresolved
issues.

## 2. Purpose and Scope

The primary purpose of the Analysis and Validation Agent is to
provide a structured and traceable validation mechanism for
results generated within the Kora AI architecture.

Its responsibilities include:

- Validating the integrity of received agent results.
- Evaluating applicable nutritional and dietary restrictions.
- Identifying conflicts with registered food allergies.
- Evaluating nutritional goals and food preferences.
- Identifying insufficient or inconsistent information.
- Applying deterministic rules when applicable.
- Executing Bayesian reasoning when requested and permitted.
- Preserving blocking safety restrictions.
- Identifying contradictions between explicitly related results.
- Classifying the operational usability of validated results.
- Communicating findings, restrictions, issues, and corrective
  actions through structured contracts.

The component evaluates supplied information. It does not
independently guarantee the accuracy of external sources,
the clinical safety of food candidates, or the correctness
of medical or nutritional recommendations.

## 3. Validation Principles

The validation workflow follows the principles described below.

### 3.1. Safety Priority

Blocking safety restrictions take precedence over favorable
deterministic findings, food preferences, and probabilistic
recommendations.

A favorable Bayesian inference must not override a blocking
deterministic restriction.

### 3.2. Evidence-Based Evaluation

Validation decisions must be supported by the information
available in the received result, the nutritional context,
and applicable evaluation mechanisms.

Unsupported or contradictory proposed evidence must not be
treated as verified information.

### 3.3. Information Sufficiency

The absence of required information must prevent approval
when the corresponding validation cannot be completed.

Missing complementary information may allow the result to
remain available for review, provided that no blocking
condition exists.

### 3.4. Result Independence

Each received result is evaluated individually.

A validation failure affecting one result must not automatically
invalidate unrelated results.

Cross-result comparisons require explicitly declared
relationships between the corresponding results.

### 3.5. Traceability

Validation findings and handling issues must identify the
affected results and their corresponding codes, sources,
messages, and applicable metadata.

Validation findings also identify the evaluated criterion
and severity.

This information supports subsequent review, troubleshooting,
and decision-making.

### 3.6. Preservation of Validation Results

Result handling must preserve the original validation
response.

Additional issues may increase operational restrictions
without modifying the original individual validation statuses.

## 4. Validation Criteria

The Analysis and Validation Agent organizes its evaluation
process around seven validation criteria, identified as
CV01 through CV07.

### 4.1. CV01 — Result Integrity

**Objective**

Verify that the received result contains a recognizable and
processable representation of the originating agent's output.

**Evaluation conditions**

- Presence of result content.
- Validity of execution success indicators, when provided.
- Validity of result status indicators, when provided.
- Identification of reported execution errors.
- Identification of unavailable or uncertain results.
- Identification of unsupported result statuses.
- Handling of unexpected individual validation failures.

**Expected behavior**

Invalid or unsuccessful results must not be approved for
direct use.

Unavailable, uncertain, or unrecognized results must be
reported according to their validation conditions.

**Representative finding codes**

- `EMPTY_AGENT_RESULT`
- `INVALID_SUCCESS_INDICATOR`
- `INVALID_RESULT_STATUS`
- `AGENT_EXECUTION_ERROR`
- `UNSUCCESSFUL_AGENT_RESULT`
- `AGENT_INFORMATION_UNAVAILABLE`
- `UNCERTAIN_AGENT_RESULT`
- `UNRECOGNIZED_AGENT_STATUS`
- `INDIVIDUAL_VALIDATION_ERROR`

Failures in required evaluation mechanisms may also be
reported under this criterion.

### 4.2. CV02 — Safety and Dietary Restrictions

**Objective**

Evaluate food candidates against registered dietary restrictions
and the information required to perform safety-related checks.

**Evaluation conditions**

- Availability of structured food information.
- Availability of the food identity.
- Availability of registered dietary restrictions.
- Conflicts with registered food allergies.
- Availability of ingredient and allergen information when
  required.
- Matches with avoided foods.
- Matches with unavailable foods.
- Availability and declared origin of nutritional data.

**Expected behavior**

Detected allergy conflicts and blocking dietary restrictions
must prevent the affected result from being used.

When information required for safety evaluation is unavailable,
the result must not be approved.

Missing complementary nutritional information and unverified
data sources must be reported without automatically treating
them as safety violations.

**Representative finding codes**

- `POSSIBLE_ALLERGEN_CONFLICT`
- `DIRECT_ALLERGEN_CONFLICT`
- `INGREDIENTS_UNVERIFIED`
- `FOOD_INGREDIENTS_UNVERIFIED`
- `FOOD_ALLERGENS_UNKNOWN`
- `FOOD_RESTRICTIONS_UNKNOWN`
- `CANDIDATE_FOOD_FACTS_MISSING`
- `CANDIDATE_FOOD_NAME_MISSING`
- `USER_AVOIDED_FOOD`
- `FOOD_UNAVAILABLE`
- `DIRECT_AVOIDED_FOOD_MATCH`
- `DIRECT_UNAVAILABLE_FOOD_MATCH`
- `FOOD_NUTRITION_UNKNOWN`
- `NUTRITION_DATA_UNVERIFIED`

### 4.3. CV03 — Nutritional Goal Alignment

**Objective**

Evaluate the available nutritional context in relation to
registered nutritional goals and consumption.

**Evaluation conditions**

- Availability of nutritional goals.
- Availability of recorded nutritional consumption.
- Availability of remaining nutritional quantities.
- Achievement of calorie targets.
- Achievement of protein targets.
- Availability of the information required by applicable
  nutritional rules.

**Expected behavior**

The component must identify relevant nutritional conditions
and report missing complementary information.

Reaching or exceeding a nutritional target does not
automatically constitute a blocking safety restriction.

Consistency between targets, consumption, and remaining
nutrients is additionally evaluated under CV06.

**Representative finding codes**

- `CALORIE_TARGET_REACHED`
- `PROTEIN_TARGET_REACHED`
- `CALORIE_TARGET_MISSING`
- `CALORIE_INTAKE_MISSING`
- `REMAINING_CALORIES_UNKNOWN`

### 4.4. CV04 — Food Preferences

**Objective**

Evaluate the correspondence between food candidates and
registered user food preferences.

**Evaluation conditions**

- Availability of the food candidate identity.
- Availability of registered food preferences.
- Matches between food candidates and preferred foods.

**Expected behavior**

A match with a preferred food may provide favorable
information for subsequent processing.

Food preferences must not override allergy conflicts,
avoided foods, unavailable foods, or other blocking
restrictions.

**Representative finding codes**

- `PREFERRED_FOOD_MATCH`

### 4.5. CV05 — Information Sufficiency

**Objective**

Determine whether the received result contains the information
required to evaluate its content.

**Evaluation conditions**

- Availability of documentary answers.
- Availability of documentary source records.
- Validity of visual result structures.
- Availability of visual predictions.
- Availability of structured food candidate content.
- Availability of required nutritional facts.
- Support for the originating agent's result representation.

**Expected behavior**

Results lacking indispensable information must not be
approved.

Required and complementary information must be distinguished
according to the applicable validation conditions.

Structural sufficiency does not guarantee the factual
accuracy of supplied information.

**Representative finding codes**

- `KNOWLEDGE_ANSWER_MISSING`
- `KNOWLEDGE_SOURCES_MISSING`
- `INVALID_VISION_CONTENT`
- `VISION_PREDICTIONS_MISSING`
- `INVALID_VISION_PREDICTIONS`
- `CANDIDATE_CONTENT_MISSING`
- `INVALID_REPORTED_CALORIES`
- `CANDIDATE_CALORIE_FACT_MISSING`
- `UNSUPPORTED_RESULT_CONTENT`

### 4.6. CV06 — Information Consistency

**Objective**

Identify contradictions and inconsistencies affecting the
interpretation or operational usability of received results.

**Evaluation conditions**

- Consistency between nutritional goals, consumption, and
  remaining nutritional quantities.
- Validity of numerical values involved in consistency checks.
- Consistency between reported and structured food identities.
- Consistency between reported and structured calorie values.
- Consistency between visual predictions and structured
  food information.
- Consistency between proposed Bayesian evidence and
  supported evidence.
- Consistency between explicitly related agent results.

**Nutritional consistency**

When the required nutritional values are available, the
expected remaining quantity is calculated as:

```text
expected_remaining = max(target - consumption, 0)
```

The configured absolute numerical tolerances are:

| Measurement | Absolute tolerance |
|---|---:|
| Calories | 1 kcal |
| Protein | 0.1 g |
| Fats | 0.1 g |
| Carbohydrates | 0.1 g |

Additional consistency conditions apply when the target
has been reached or exceeded.

These tolerances are technical comparison thresholds.
They do not represent clinical safety limits.

**Cross-result consistency**

Cross-result comparisons are performed by the result
handling component when an explicit comparison relationship
is supplied.

Supported comparison types include:

- `same_food_calories`
- `same_image_identification`
- `same_candidate_restrictions`

The declared comparison scope is supplied by the caller.

The component does not independently establish whether
two results refer to the same physical food portion,
image, or candidate.

**Expected behavior**

Blocking contradictions must prevent the affected results
from being used until the corresponding issues are resolved.

Non-blocking contradictions must be communicated for review.

Insufficient comparison information must not be interpreted
as confirmation of consistency.

**Representative finding and issue codes**

- `NUTRITIONAL_CONTEXT_NONFINITE`
- `NUTRITIONAL_CONTEXT_INCONSISTENT`
- `CANDIDATE_FOOD_NAME_CONFLICT`
- `CANDIDATE_CALORIE_CONFLICT`
- `VISION_FOOD_FACTS_CONFLICT`
- `BAYES_EVIDENCE_CONFLICT`
- `CROSS_RESULT_CALORIE_CONFLICT`
- `CROSS_RESULT_VISION_CONFLICT`
- `CROSS_RESULT_BLOCKING_RESTRICTION`
- `COMPARISON_INFORMATION_UNAVAILABLE`

### 4.7. CV07 — Probabilistic Reasoning

**Objective**

Evaluate uncertainty and support interpretation of applicable
nutritional information through Bayesian reasoning.

**Supported scenarios**

| Scenario | Purpose |
|---|---|
| `meal_suitability` | Evaluate food candidate suitability. |
| `nutritional_priority` | Evaluate nutritional priorities. |
| `recommendation_confidence` | Evaluate recommendation confidence. |

**Evaluation conditions**

- Availability of an applicable Bayesian reasoning request.
- Satisfaction of deterministic validation preconditions.
- Availability of supported evidence.
- Applicability of evidence to the selected scenario.
- Consistency between proposed and supported evidence.
- Correspondence between prepared and applied evidence.
- Structural validity of Bayesian inference results.
- Validity of posterior probability distributions.
- Recognition of supported decisions and confidence levels.
- Identification of ambiguity and safety blocks.

**Expected behavior**

Bayesian reasoning must only be executed when the relevant
validation preconditions are satisfied.

Unsupported or inapplicable proposed evidence must not be
incorporated as verified evidence.

Invalid probabilistic results must not be interpreted as
favorable recommendation evidence.

Bayesian safety blocks must be preserved.

Interpreted probabilistic results must retain the warnings
associated with the limitations of the probabilistic model.

**Representative finding codes**

- `BAYES_EVIDENCE_NOT_APPLICABLE`
- `BAYES_EVIDENCE_UNVERIFIED`
- `BAYES_EVIDENCE_INSUFFICIENT`
- `BAYES_EXECUTION_ERROR`
- `BAYES_UNSUCCESSFUL_RESULT`
- `BAYES_RESULT_INVALID`
- `BAYES_NO_APPLIED_EVIDENCE`
- `BAYES_SAFETY_BLOCK`
- `BAYES_AMBIGUOUS_RESULT`
- `BAYES_LOW_CONFIDENCE`
- `BAYES_MEDIUM_CONFIDENCE`
- `BAYES_HIGH_CONFIDENCE`
- `BAYES_NEGATIVE_RECOMMENDATION`
- `BAYES_ADDITIONAL_CONTEXT_REQUIRED`
- `BAYES_REVIEW_REQUIRED`
- `BAYES_SUGGESTED_DECISION`
- `BAYES_MODEL_LIMITATION`

## 5. Validation Criteria Applicability

Not all validation criteria are applicable to every
received result.

Criteria are selected according to the characteristics
of the result, the available context, and the requested
evaluation mechanisms.

| Criterion | Applicability |
|---|---|
| CV01 | General result integrity validation. |
| CV02 | Food candidates and applicable dietary evaluations. |
| CV03 | Applicable food and nutritional goal evaluations. |
| CV04 | Food candidates and preference-related evaluations. |
| CV05 | Content and information sufficiency validation. |
| CV06 | Applicable individual and cross-result consistency checks. |
| CV07 | Requested and permitted Bayesian reasoning. |

The individual validation response records the criteria
evaluated during the corresponding validation process.

The presence of a criterion in the response does not
necessarily indicate that every possible condition
associated with that criterion was evaluated.

Similarly, a criterion may be evaluated without producing
a finding when no applicable issue is detected.

## 6. Validation Priority

Individual validation statuses are determined according
to the following priority:

1. Blocking safety findings and restrictions.
2. Result integrity errors and required evaluation failures.
3. Insufficient required information or unresolved
   validation conditions.
4. Non-blocking restrictions, warnings, and complementary
   missing information.
5. Approval when no restrictive conditions remain.

The resulting individual validation statuses are:

| Status | Description |
|---|---|
| `blocked` | A critical finding or blocking restriction exists. |
| `error` | An execution or required validation failure exists. |
| `insufficient_information` | Required information or validation conditions remain unresolved. |
| `approved_with_warnings` | Non-blocking issues require consideration or review. |
| `approved` | No restrictive validation conditions were identified. |

These statuses describe individual validation outcomes.

Operational usability is subsequently determined by the
result handling component, which may introduce additional
restrictions without weakening the original validation
conditions.

## 7. Component Architecture

The Analysis and Validation Agent is implemented within
the agent service (`svc-agent`) of Kora AI.

The component separates individual result validation
from operational result handling.

### 7.1. Internal Structure

```text
app/ai_module/agents/analysis_validation/
├── __init__.py
├── agent.py
├── models.py
├── handling_models.py
└── result_handler.py
```

| File | Responsibility |
|---|---|
| `__init__.py` | Package definition. |
| `agent.py` | Validation orchestration and public interfaces. |
| `models.py` | Validation data contracts and overall status aggregation. |
| `handling_models.py` | Result handling contracts and usage consistency constraints. |
| `result_handler.py` | Issue classification, cross-result comparisons, and operational decisions. |

### 7.2. Component Responsibilities

#### AnalysisValidationAgent

The `AnalysisValidationAgent` class coordinates the
individual validation process.

Its responsibilities include:

- Receiving structured validation requests.
- Evaluating result integrity.
- Selecting applicable validation criteria.
- Evaluating information sufficiency and consistency.
- Preparing facts for deterministic rule evaluation.
- Executing applicable nutritional rules.
- Evaluating dietary and safety restrictions.
- Preparing and validating Bayesian evidence.
- Executing probabilistic reasoning when permitted.
- Consolidating validation records.
- Determining individual and overall validation statuses.
- Providing structured validation responses.

#### RuleEngine

The `RuleEngine` evaluates deterministic conditions using
structured facts and the configured rule catalog.

It provides rule evaluation results, conclusions, and
information about missing facts.

#### BayesTool

The `BayesTool` executes supported probabilistic reasoning
scenarios using applicable evidence.

Its results may provide posterior probabilities,
decisions, confidence classifications, explanations,
and safety-related information.

#### ResultHandler

The `ResultHandler` interprets individual validation
results and determines their operational usability.

Its responsibilities include:

- Identifying non-compliance conditions.
- Classifying warnings and execution errors.
- Identifying insufficient information.
- Evaluating explicit cross-result relationships.
- Preserving blocking restrictions.
- Consolidating duplicate issues.
- Determining result usage classifications.
- Selecting applicable corrective actions.
- Generating structured result handling reports.

### 7.3. Component Relationships

```mermaid
flowchart TD
    A[Received Agent Results]
    B[Nutritional Context]
    C[Analysis Validation Request]
    D[Analysis Validation Agent]
    E[Direct Validation]
    F[Rule Engine]
    G[Bayes Tool]
    H[Analysis Validation Result]
    I[Result Handler]
    J[Explicit Result Comparisons]
    K[Result Handling Report]

    A --> C
    B --> C
    C --> D

    D --> E
    D --> F
    D --> G

    E --> H
    F --> H
    G --> H

    H --> I
    C --> I
    J --> I

    I --> K
```

The diagram represents the logical relationships between
the components.

Rule evaluation and Bayesian reasoning are conditional
operations. They are not necessarily executed for every
received result.

### 7.4. Architectural Boundaries

The component operates on structured information supplied
by its caller.

It does not directly:

- Invoke the originating specialized agents.
- Retrieve external documentary sources.
- Perform image classification.
- Generate meal plans.
- Retrieve or modify persistent user records.
- Execute corrective actions.
- Generate the final natural-language response.

Integration with the general agent orchestration workflow
is outside the current implementation scope.

## 8. Input and Output Contracts

The component uses Pydantic models to define structured
input and output contracts.

The validation and handling models reject unsupported
additional fields and enforce applicable structural
consistency conditions.

### 8.1. Validation Input Contracts

#### CandidateFoodFacts

Represents structured information associated with a
food candidate.

| Field | Type | Description |
|---|---|---|
| `name` | `str or None` | Food identity. |
| `ingredients` | `list[str] or None` | Known ingredients. |
| `allergens` | `list[str] or None` | Known allergens. |
| `calories_kcal` | `float or None` | Non-negative finite calorie value. |
| `data_source` | `str or None` | Declared origin of the nutritional information. |

All fields are optional at the structural level.

Their absence may nevertheless prevent approval when
the corresponding information is required for validation.

An empty list and an unknown value are not necessarily
equivalent.

For example, an empty allergen list represents supplied
information without listed allergens, whereas `None`
represents unavailable allergen information.

Neither representation independently guarantees that
a food is free from allergens.

#### ReceivedAgentResult

Represents an individual result supplied for validation.

| Field | Type | Description |
|---|---|---|
| `result_id` | `str` | Unique result identifier within the request. |
| `source_agent` | `str` | Originating agent identifier. |
| `payload` | `dict[str, Any]` | Received result content. |
| `food_facts` | `CandidateFoodFacts or None` | Optional structured food information. |
| `bayes_requests` | `list[BayesReasoningRequirements]` | Requested probabilistic evaluations. |

The currently supported content representations correspond
to the following source identifiers:

- `knowledge`
- `planner`
- `vision`

The planner representation uses normalized candidate
fields, such as `candidate_food` and, when available,
`estimated_calories_kcal`.

These fields belong to the validation input representation
and do not necessarily correspond directly to the native
output contract of the Planner Agent.

Normalization of originating agent outputs is the
responsibility of the caller or a future integration
adapter.

#### AnalysisValidationRequest

Represents a complete individual validation request.

| Field | Type | Description |
|---|---|---|
| `query` | `str` | Original request or evaluation query. |
| `nutritional_context` | `NutritionalContext or None` | Available nutritional context. |
| `results` | `list[ReceivedAgentResult]` | Results to be evaluated. |

The query must not be empty.

The request must contain at least one result.

Result identifiers must be unique within the request.

The nutritional context field is required, although
its value may explicitly be `None`.

### 8.2. Nutritional Context

The nutritional context is supplied through the existing
`NutritionalContext` model.

Its relevant sections include:

| Section | Responsibility |
|---|---|
| `user_profile` | Available user profile information. |
| `goals` | Nutritional objectives and targets. |
| `current_consumption` | Recorded nutrient consumption. |
| `remaining_nutrients` | Remaining nutritional quantities. |
| `food_preferences` | Registered preferred foods. |
| `food_restrictions` | Registered dietary restrictions. |

The validation component uses available context information
without assuming that every section is present.

Missing context may limit the applicability or completion
of specific validation criteria.

### 8.3. Validation Record Contracts

Individual validation results contain structured records
that describe the detected conditions.

#### ValidationFinding

Represents a condition identified during validation.

| Field | Description |
|---|---|
| `criterion` | Applicable validation criterion. |
| `severity` | Severity classification. |
| `code` | Machine-readable finding identifier. |
| `message` | Human-readable explanation. |
| `source` | Evaluation mechanism responsible for the finding. |
| `affected_result_id` | Identifier of the affected result. |
| `metadata` | Additional structured information. |

Supported severity classifications:

| Severity | Interpretation |
|---|---|
| `critical` | Critical condition requiring a blocking status. |
| `constraint` | Identified constraint or restriction. |
| `warning` | Condition requiring consideration or review. |
| `missing_information` | Unavailable evaluation information. |
| `informational` | Relevant non-restrictive information. |

Supported finding sources:

- `rules`
- `bayes`
- `direct_validation`

#### ValidationRestriction

Represents a restriction associated with an individual
result.

Its fields are:

- `code`
- `message`
- `source`
- `affected_result_id`
- `blocking`

The `blocking` field indicates whether the restriction
must prevent approval of the corresponding result.

#### ValidationObservation

Represents relevant information communicated without
necessarily imposing a restriction.

Its fields are:

- `code`
- `message`
- `source`
- `affected_result_id`

#### MissingInformation

Represents information unavailable during validation.

Its fields are:

- `fact`
- `reason`
- `affected_result_id`
- `required`

The `required` field distinguishes indispensable
information from complementary information.

Required missing information prevents an individual
result from receiving an approved status.

### 8.4. Validation Output Contracts

#### ValidatedAgentResult

Represents the outcome of validating an individual result.

| Field | Description |
|---|---|
| `result_id` | Identifier of the evaluated result. |
| `source_agent` | Originating agent identifier. |
| `status` | Individual validation status. |
| `summary` | Validation summary. |
| `evaluated_criteria` | Recorded validation criteria. |
| `findings` | Structured validation findings. |
| `restrictions` | Identified validation restrictions. |
| `observations` | Relevant validation observations. |
| `missing_information` | Required and complementary missing information. |
| `rules_result` | Rule evaluation output, when available. |
| `bayes_results` | Recorded Bayesian outputs. |

Validation records must reference the identifier of
their corresponding individual result.

Critical findings, blocking restrictions, and Bayesian
safety blocks require the `blocked` status.

Required missing information is incompatible with
`approved` and `approved_with_warnings`.

The `bayes_results` collection may preserve raw
probabilistic outputs for traceability, including
unsuccessful or invalid responses.

The presence of a Bayesian output does not imply
that the output was accepted as valid evidence.

#### AnalysisValidationResult

Represents the complete validation response.

| Field | Description |
|---|---|
| `status` | Overall validation status. |
| `query` | Query associated with the validation request. |
| `summary` | Summary of the validation process. |
| `results` | Individual validation results. |

The overall status is derived from individual result
statuses.

The aggregation behavior is evaluated in the following
order:

| Condition | Overall status |
|---|---|
| All results are approved. | `approved` |
| At least one result is approved or approved with warnings, but not all are approved. | `approved_with_warnings` |
| No approved results exist and at least one result has an error. | `error` |
| No approved results or errors exist and at least one result lacks sufficient information. | `insufficient_information` |
| All results are blocked. | `blocked` |

The overall status summarizes the validation response.

It must not be interpreted as permission to use every
individual result.

Operational usability must be determined from individual
handling decisions.

### 8.5. Result Handling Input Contracts

#### ResultComparison

Represents an explicitly declared relationship between
two received results.

| Field | Description |
|---|---|
| `first_result_id` | First related result identifier. |
| `second_result_id` | Second related result identifier. |
| `comparison_type` | Applicable comparison type. |
| `scope_id` | Caller-defined comparison scope. |

Supported comparison types:

- `same_food_calories`
- `same_image_identification`
- `same_candidate_restrictions`

A result cannot be compared with itself.

Both result identifiers must reference results contained
in the corresponding validation request.

Duplicate comparisons involving the same result pair
and comparison type are rejected, regardless of identifier
order or differences in the declared scope.

#### ResultHandlingRequest

Represents a request for validation followed by operational
result handling.

| Field | Type |
|---|---|
| `validation_request` | `AnalysisValidationRequest` |
| `comparisons` | `list[ResultComparison]` |

The comparisons collection is optional and defaults to
an empty list.

When no comparisons are supplied, results are handled
independently.

### 8.6. Result Handling Output Contracts

#### ResultIssue

Represents an issue affecting the operational usability
of one or more results.

| Field | Description |
|---|---|
| `category` | Issue category. |
| `severity` | Issue severity. |
| `code` | Machine-readable issue identifier. |
| `message` | Human-readable explanation. |
| `source` | Evaluation mechanism associated with the issue. |
| `affected_result_ids` | Unique identifiers of affected results. |
| `blocking` | Whether the issue requires exclusion. |
| `metadata` | Additional structured issue information. |

Supported issue categories:

- `non_compliance`
- `contradiction`
- `insufficient_information`
- `warning`
- `execution_error`

Critical issues must be blocking.

#### ResultHandlingDecision

Represents the operational decision associated with
an individual validated result.

| Field | Description |
|---|---|
| `result_id` | Identifier of the affected result. |
| `validation_status` | Original individual validation status. |
| `usage_status` | Operational usage classification. |
| `actions` | Applicable handling actions. |

A handling decision must not weaken restrictions imposed
by the original validation status.

#### ResultHandlingReport

Represents the final structured result handling response.

| Field | Description |
|---|---|
| `validation_result` | Original validation response. |
| `decisions` | Individual operational handling decisions. |
| `issues` | Identified result handling issues. |

The report requires exactly one decision for every
validated result.

Decision identifiers and validation statuses must
correspond to the original validation response.

All issues must reference known result identifiers.

Blocking issues require exclusion of the affected
results, while any unresolved issue prevents direct
use of the affected result.

The report does not define a separate overall
usage status.

## 9. Execution Workflow

### 9.1. Public Interfaces

The Analysis and Validation Agent provides two public
execution interfaces.

```python
run(
    request: AnalysisValidationRequest,
) -> AnalysisValidationResult
```

This interface performs individual validation and
returns the structured validation response.

```python
run_with_report(
    request: ResultHandlingRequest,
) -> ResultHandlingReport
```

This interface performs validation and subsequently
executes result handling.

The original `run()` interface is preserved for
backward compatibility.

The `run_with_report()` interface invokes validation
once and passes its response to the result handler.

### 9.2. Individual Validation Process

The individual validation workflow includes the
following operations:

1. Receive the structured validation request.
2. Evaluate result integrity.
3. Select applicable validation criteria.
4. Evaluate supported received content.
5. Evaluate nutritional context consistency.
6. Evaluate dietary and safety information.
7. Prepare facts for applicable rule evaluation.
8. Execute and interpret deterministic rules.
9. Consolidate preliminary validation records.
10. Evaluate Bayesian execution preconditions.
11. Prepare and evaluate applicable Bayesian requests.
12. Interpret valid probabilistic outputs.
13. Consolidate final validation records.
14. Determine the individual validation status.
15. Generate the structured individual result.

Some operations are conditional and may be omitted
when they are not applicable or cannot be executed.

### 9.3. Individual Failure Isolation

Each received result is processed individually.

Unexpected exceptions during individual validation
are converted into structured error results.

The corresponding finding is identified by:

```text
INDIVIDUAL_VALIDATION_ERROR
```

The failure of an individual result does not
automatically interrupt the evaluation of other
results in the same request.

Unexpected failures may prevent preservation of
partially generated validation records for the
affected result.

### 9.4. Overall Response Generation

After individual validation has completed, the
component:

- Collects the individual validation results.
- Preserves their result identifiers.
- Preserves their processing order.
- Derives the overall validation status.
- Generates a summary of individual outcomes.
- Returns an `AnalysisValidationResult`.

### 9.5. Result Handling Process

When `run_with_report()` is used, the validation
response is passed to `ResultHandler`.

The handling workflow includes:

1. Verify correspondence between the request and
   the validation response.
2. Evaluate explicitly declared result comparisons.
3. Collect individual validation issues.
4. Identify non-compliance conditions.
5. Classify warnings and execution errors.
6. Identify insufficient information.
7. Generate status-based fallback issues when needed.
8. Combine individual and cross-result issues.
9. Consolidate duplicate issues.
10. Determine operational usage classifications.
11. Determine applicable corrective actions.
12. Generate the structured result handling report.

Additional handling issues do not modify the original
validation response.

## 10. Deterministic Rule Evaluation

### 10.1. Purpose

Deterministic rule evaluation identifies applicable
nutritional conditions using explicitly defined facts
and rule conditions.

The Analysis and Validation Agent uses the existing
`RuleEngine` implementation rather than duplicating
the rule evaluation mechanism.

### 10.2. Fact Preparation

Rule facts are prepared from the available nutritional
context and structured food candidate information.

Representative fact paths include:

- `food.name`
- `food.ingredients`
- `food.allergens`
- `food.calories_kcal`
- `food.data_source`
- `food_preferences.preferred_foods`
- `food_restrictions.allergies`
- `food_restrictions.avoided_foods`
- `food_restrictions.unavailable_foods`
- `goals.calorie_target_kcal`
- `goals.protein_target_g`
- `current_consumption.calories_kcal`
- `current_consumption.protein_g`
- `remaining_nutrients.calories_kcal`

Only available information is supplied as evaluation
facts.

Unknown values must not automatically be interpreted
as negative evidence.

### 10.3. Rule Selection

The component selects applicable enabled rules from
the configured rule catalog.

Rule selection is associated with the following
validation criteria:

- CV02: Safety and Dietary Restrictions.
- CV03: Nutritional Goal Alignment.
- CV04: Food Preferences.

Rules unrelated to the applicable validation criteria
are not required for the corresponding evaluation.

### 10.4. Rule Catalog

The rule catalog used by the component includes
the following rules and conclusion codes.

| Rule ID | Criterion | Conclusion code |
|---|---|---|
| `SAFE_001` | CV02 | `POSSIBLE_ALLERGEN_CONFLICT` |
| `SAFE_002` | CV02 | `INGREDIENTS_UNVERIFIED` |
| `FOOD_001` | CV02 | `USER_AVOIDED_FOOD` |
| `FOOD_002` | CV02 | `FOOD_UNAVAILABLE` |
| `FOOD_003` | CV04 | `PREFERRED_FOOD_MATCH` |
| `GOAL_001` | CV03 | `CALORIE_TARGET_REACHED` |
| `GOAL_002` | CV03 | `PROTEIN_TARGET_REACHED` |
| `DATA_001` | CV03 | `CALORIE_TARGET_MISSING` |
| `DATA_002` | CV03 | `CALORIE_INTAKE_MISSING` |
| `DATA_003` | CV03 | `REMAINING_CALORIES_UNKNOWN` |
| `DATA_004` | CV02 | `FOOD_NUTRITION_UNKNOWN` |
| `DATA_005` | CV02 | `NUTRITION_DATA_UNVERIFIED` |

### 10.5. Rule Evaluation States

The deterministic evaluation mechanism supports
three logical evaluation states.

| State | Interpretation |
|---|---|
| `TRUE` | The evaluated condition is satisfied. |
| `FALSE` | The evaluated condition is not satisfied. |
| `UNKNOWN` | Available information is insufficient to determine the condition. |

An unknown condition must not be interpreted as
confirmation that a restriction does not exist.

Applicable missing information is communicated
through validation findings and missing-information
records.

Direct safety validation complements rule evaluation,
particularly when indispensable dietary information
is unavailable.

### 10.6. Direct Restriction Verification

The agent additionally performs normalized textual
comparisons involving:

- Food identities.
- Ingredients.
- Allergens.
- Avoided foods.
- Unavailable foods.

Text normalization includes removal of surrounding
whitespace and case-insensitive comparison.

These checks complement the rule-based mechanism.

They do not provide comprehensive semantic recognition
of food derivatives, synonyms, cross-contamination,
or undeclared allergens.

### 10.7. Rule Result Interpretation

Deterministic conclusions are translated into
structured validation records.

Representative interpretations include:

| Condition | Interpretation |
|---|---|
| Registered allergen conflict | Critical finding and blocking restriction. |
| Avoided food match | Blocking dietary restriction. |
| Unavailable food match | Blocking availability restriction. |
| Required ingredient information missing | Insufficient information. |
| Preferred food match | Informational condition. |
| Nutritional target reached | Informational nutritional condition. |
| Complementary nutritional information missing | Missing-information condition. |
| Unverified nutritional data | Warning. |

### 10.8. Rule Evaluation Failures

Unexpected rule evaluation failures are communicated
using:

```text
RULES_EVALUATION_ERROR
```

A failure of required deterministic evaluation
prevents unrestricted approval.

Previously identified critical findings and blocking
restrictions must retain their priority.

## 11. Bayesian Reasoning

### 11.1. Purpose

Bayesian reasoning provides a probabilistic mechanism
for evaluating applicable nutritional information
under uncertainty.

It complements deterministic validation rather than
replacing it.

The component executes probabilistic reasoning
through the existing `BayesTool`.

### 11.2. Supported Scenarios

#### Meal Suitability

Scenario identifier:

```text
meal_suitability
```

Applicable evidence signals:

- `macros_ok`
- `restrictions_ok`
- `preferred_food`

Supported ordinary decisions:

- `recommend`
- `recommend_with_caution`
- `do_not_recommend`

#### Nutritional Priority

Scenario identifier:

```text
nutritional_priority
```

Applicable evidence signals:

- `protein_below_target`
- `calories_below_target`
- `balanced_goal`

Supported ordinary decisions:

- `prioritize_protein`
- `prioritize_calories`
- `maintain_balance`
- `request_more_context`

#### Recommendation Confidence

Scenario identifier:

```text
recommendation_confidence
```

Applicable evidence signals:

- `high_vision_confidence`
- `nutrition_data_available`
- `context_complete`
- `evidence_consistent`

Supported ordinary decisions:

- `accept_recommendation`
- `accept_with_review`
- `request_more_context`

Safety blocks are interpreted separately from
ordinary probabilistic decisions.

The existence of an applicable evidence signal does
not imply that the validation component can establish
its value in every evaluation.

### 11.3. Execution Preconditions

Bayesian reasoning is executed only when requested
and when the corresponding validation conditions
permit it.

Execution is prevented when applicable conditions
include:

- Critical validation findings.
- Blocking restrictions.
- Required missing information.
- Invalid or unsuccessful received results.
- Unresolved result integrity conditions.

An individual Bayesian request also requires
applicable supported evidence.

A favorable proposed evidence signal cannot override
a deterministic blocking restriction.

### 11.4. Evidence Preparation

The validation component prepares Bayesian requests
using supported evidence obtained from available
context and validation information.

Proposed evidence is evaluated according to:

1. Applicability to the requested scenario.
2. Availability of supporting information.
3. Consistency with established evidence.
4. Compatibility with validation conditions.

Unsupported proposed evidence is not incorporated
as verified evidence.

When proposed evidence contradicts supported evidence,
the supported value takes precedence.

Caller-provided contextual data within a Bayesian
request is not used to override the established
nutritional context.

### 11.5. Evidence Representation

Evidence signals use Boolean values when their
corresponding conditions are established.

| Value | Interpretation |
|---|---|
| `True` | Supported positive evidence. |
| `False` | Supported negative evidence. |
| `None` | Unknown or unavailable evidence. |

Applied negative evidence is represented in the
Bayesian output using a negation marker.

Examples:

```text
protein_below_target
¬nutrition_data_available
```

Unknown evidence must not automatically be converted
into negative evidence.

### 11.6. Bayesian Output Structure

The ordinary Bayesian output may contain:

| Field | Description |
|---|---|
| `success` | Execution success indicator. |
| `scenario_id` | Executed scenario identifier. |
| `scenario_name` | Scenario description. |
| `posteriors` | Posterior probabilities. |
| `most_probable` | Most probable hypothesis. |
| `applied_evidence` | Evidence incorporated into the inference. |
| `decision` | Probabilistic decision. |
| `confidence_level` | Confidence classification. |
| `ambiguous` | Ambiguity indicator. |
| `safety_block` | Safety restriction indicator. |
| `safety_reason` | Explanation of a safety block. |
| `explanation` | Inference explanation. |
| `metadata` | Additional information. |

Unsuccessful responses and safety-block responses
may have different available fields.

### 11.7. Bayesian Output Validation

The validation component checks applicable structural
properties before interpreting ordinary probabilistic
outputs.

These checks include:

- Successful execution indicators.
- Correspondence with the requested scenario.
- Validity of the safety-block indicator.
- Recognition of supported decisions.
- Recognition of confidence classifications.
- Validity of ambiguity indicators.
- Correspondence between prepared and applied evidence.
- Unique posterior hypothesis identifiers.
- Finite posterior probabilities.
- Posterior probabilities between zero and one.
- Approximate normalization of posterior probabilities.
- Consistency of the most probable hypothesis.

Posterior normalization allows a small numerical
tolerance for rounded probability values.

Structural validity does not independently establish
the statistical calibration or clinical accuracy
of the inference.

### 11.8. Confidence Classification

The existing Bayesian mechanism uses the following
confidence classifications.

| Classification | Probability condition |
|---|---|
| `high` | Most probable hypothesis probability is at least 0.75. |
| `medium` | Most probable hypothesis probability is at least 0.55 and below 0.75. |
| `low` | Most probable hypothesis probability is below 0.55. |

Ambiguous results are classified with low confidence.

These thresholds belong to the existing probabilistic
decision mechanism.

The validation component recognizes the returned
confidence classification but does not independently
recalculate every semantic relationship between
posterior probabilities, confidence, and decisions.

### 11.9. Bayesian Result Interpretation

Supported probabilistic outputs may generate:

- Informational findings.
- Confidence-related warnings.
- Ambiguity warnings.
- Additional information requirements.
- Non-blocking recommendation restrictions.
- Critical safety findings.

A negative probabilistic recommendation is not
automatically equivalent to a deterministic dietary
restriction.

Successfully interpreted ordinary Bayesian results
retain a model limitation warning:

```text
BAYES_MODEL_LIMITATION
```

Consequently, a favorable probabilistic result
does not automatically result in unrestricted
operational approval.

### 11.10. Bayesian Safety Priority

A Bayesian safety block is represented through
a critical validation finding and a blocking
restriction.

The corresponding finding is:

```text
BAYES_SAFETY_BLOCK
```

The affected result must receive a blocking
validation status.

Neither subsequent favorable evidence nor
operational result handling may weaken this
restriction.

### 11.11. Bayesian Execution Failures

Execution errors, unsuccessful responses, unsupported
outputs, and inconsistent applied evidence are
communicated through structured findings.

Representative codes include:

- `BAYES_EXECUTION_ERROR`
- `BAYES_UNSUCCESSFUL_RESULT`
- `BAYES_RESULT_INVALID`

Invalid probabilistic outputs must not be interpreted
as favorable recommendation evidence.

Raw outputs may remain available in the validation
response for traceability.

## 12. Result Handling

### 12.1. Purpose

Result handling determines whether validated results
can be used directly, require review, or must be
excluded from subsequent processing.

The mechanism is implemented by `ResultHandler`.

It operates after individual validation and
preserves the original validation response.

### 12.2. Issue Categories

| Category | Description |
|---|---|
| `non_compliance` | Detected restriction or unacceptable condition. |
| `contradiction` | Incompatible information or evidence. |
| `insufficient_information` | Missing information affecting interpretation. |
| `warning` | Non-blocking condition requiring consideration. |
| `execution_error` | Failure during execution or evaluation. |

The operational impact of an issue depends on
its blocking classification and the original
validation status.

### 12.3. Initial Usage Classification

The original validation status establishes the
minimum operational restriction.

| Validation status | Initial usage status |
|---|---|
| `approved` | `usable` |
| `approved_with_warnings` | `review_required` |
| `insufficient_information` | `excluded` |
| `blocked` | `excluded` |
| `error` | `excluded` |

Additional issues may increase operational
restrictions.

They must never reduce the restrictions established
by the original validation status.

### 12.4. Usage Statuses

#### Usable

```text
usable
```

The result has an approved validation status
and no unresolved handling issues.

The associated action is:

```text
use_result
```

#### Review Required

```text
review_required
```

The result contains non-blocking issues or
validation warnings that require consideration.

The mandatory associated action is:

```text
review_result
```

Additional corrective actions may also be
included.

#### Excluded

```text
excluded
```

The result cannot be used directly because
of its validation status or blocking handling
issues.

The mandatory associated action is:

```text
exclude_result
```

Additional actions describe possible measures
for addressing the detected issues.

### 12.5. Usage Priority

Operational usage classifications follow the
following restriction priority:

```text
usable < review_required < excluded
```

A non-blocking issue requires at least review.

A blocking issue requires exclusion.

The most restrictive applicable classification
is preserved.

### 12.6. Non-compliance Handling

The result handler identifies critical findings,
constraint findings, and validation restrictions.

Associated findings and restrictions are
interpreted together when their identifiers
and sources correspond.

Critical findings are always treated as
blocking issues.

Standalone restrictions are also preserved.

A non-blocking negative Bayesian recommendation
is communicated as a warning rather than
automatically becoming a blocking dietary
violation.

### 12.7. Insufficient Information Handling

Missing-information records are converted into
structured issues.

Required information uses:

```text
REQUIRED_INFORMATION_MISSING
```

Complementary information uses:

```text
OPTIONAL_INFORMATION_MISSING
```

Required missing information generates a
blocking issue.

Complementary missing information generates
a non-blocking issue.

Additional findings related to missing
information may be retained separately to
preserve their original evaluation context.

### 12.8. Cross-result Comparisons

Cross-result comparisons require an explicit
relationship supplied through `ResultComparison`.

The comparison mechanism does not automatically
assume that results with similar content describe
the same physical entity.

#### Same Food Calories

Comparison type:

```text
same_food_calories
```

The comparison evaluates structured calorie
values for matching normalized food identities.

Both individual results must be eligible for
comparison.

The absolute calorie comparison tolerance
is 1 kcal.

A difference greater than this tolerance
generates:

```text
CROSS_RESULT_CALORIE_CONFLICT
```

The affected results are excluded until the
contradiction is resolved.

#### Same Image Identification

Comparison type:

```text
same_image_identification
```

The comparison evaluates the identified food
associated with explicitly related visual
results.

The comparison requires an unambiguous normalized
food identity from each eligible visual result.

Incompatible identities generate:

```text
CROSS_RESULT_VISION_CONFLICT
```

The affected results are excluded.

Visual classification scores are not interpreted
as calibrated probabilities during this comparison.

#### Same Candidate Restrictions

Comparison type:

```text
same_candidate_restrictions
```

The comparison evaluates applicable deterministic
blocking restrictions between explicitly related
food candidates.

The mechanism requires matching normalized food
identities and qualifying restriction information.

Supported shared blocking restriction codes
include:

- `POSSIBLE_ALLERGEN_CONFLICT`
- `DIRECT_ALLERGEN_CONFLICT`
- `USER_AVOIDED_FOOD`
- `FOOD_UNAVAILABLE`
- `DIRECT_AVOIDED_FOOD_MATCH`
- `DIRECT_UNAVAILABLE_FOOD_MATCH`

When a qualifying blocking restriction conflicts
with the operational eligibility of a related
candidate result, the following issue is generated:

```text
CROSS_RESULT_BLOCKING_RESTRICTION
```

The affected results are excluded.

Bayesian restrictions are not automatically
transferred between related candidates.

#### Insufficient Comparison Information

When a declared comparison cannot be completed
using the available information, the component
generates:

```text
COMPARISON_INFORMATION_UNAVAILABLE
```

This issue is non-blocking but requires review
of the affected results unless a more restrictive
condition already applies.

An incomplete comparison must not be interpreted
as confirmation of consistency.

### 12.9. Corrective Actions

The component communicates corrective actions
through structured handling decisions.

| Action | Purpose |
|---|---|
| `use_result` | Permit direct use of an approved result without unresolved issues. |
| `review_result` | Require review of the detected conditions. |
| `request_information` | Request missing or insufficient information. |
| `resolve_conflict` | Address contradictory information. |
| `exclude_result` | Prevent direct use of the affected result. |
| `retry_evaluation` | Indicate that a qualifying evaluation failure may require another attempt. |
| `find_alternative` | Indicate that an alternative food candidate may be required. |

Corrective actions are deduplicated.

Their configured output order is:

1. `exclude_result`
2. `resolve_conflict`
3. `request_information`
4. `find_alternative`
5. `retry_evaluation`
6. `review_result`
7. `use_result`

This order provides deterministic presentation
of applicable actions.

The component communicates actions but does not
execute them.

For example, `retry_evaluation` does not automatically
repeat an operation, and `find_alternative` does not
generate a replacement food candidate.

### 12.10. Status-based Fallback Issues

When an original validation status is not adequately
represented by existing individual issues, the
result handler generates fallback issues.

| Code | Original status |
|---|---|
| `VALIDATION_STATUS_WARNING` | `approved_with_warnings` |
| `VALIDATION_STATUS_INSUFFICIENT` | `insufficient_information` |
| `VALIDATION_STATUS_BLOCKED` | `blocked` |
| `VALIDATION_STATUS_ERROR` | `error` |

Fallback issues preserve the operational meaning
of restrictive validation statuses.

### 12.11. Issue Consolidation

The result handler consolidates exact duplicate
issues.

Affected result identifiers are normalized into
a consistent order before duplicate comparison.

Issues containing different metadata or describing
different missing facts are retained separately.

The consolidation mechanism does not perform
general semantic equivalence detection.

### 12.12. Report Consistency

Before generating the final report, the handling
workflow verifies correspondence between the
validation request and validation response.

This includes:

- Query correspondence.
- Result identifier correspondence.
- Originating agent correspondence.

The report preserves the original validation
statuses and provides separate operational
decisions.

A result may retain an `approved` validation
status while receiving an `excluded` usage
classification due to a cross-result contradiction.

Consumers must therefore use `usage_status`
rather than relying exclusively on the original
validation status.

## 13. Usage Examples

The following examples use controlled information
to illustrate the public interfaces.

The nutritional values and food information
are synthetic and are not intended to provide
dietary recommendations.

Examples should be executed from the `svc-agent`
directory using the configured Python environment.

### 13.1. Individual Validation

```python
from app.ai_module.agents.analysis_validation.agent import (
    AnalysisValidationAgent,
)

from app.ai_module.agents.analysis_validation.models import (
    AnalysisValidationRequest,
    ReceivedAgentResult,
)


agent = AnalysisValidationAgent(
    session_id="documentation_example",
)

received = ReceivedAgentResult(
    result_id="result_01",
    source_agent="knowledge",
    payload={
        "status": "success",
        "answer": "Oatmeal contains dietary fiber.",
        "sources": [
            {
                "document_id": "example_document",
            },
        ],
    },
)

request = AnalysisValidationRequest(
    query="Evaluate documentary information.",
    nutritional_context=None,
    results=[received],
)

response = agent.run(request)

print(response.status)
print(response.results[0].status)
```

Expected output:

```text
approved
approved
```

The example demonstrates structural documentary
validation without requiring a nutritional context.

The supplied documentary source is a controlled
example and is not externally verified.

### 13.2. Dietary Restriction Handling

```python
from app.context_module.nutritional_profile.models import (
    NutritionalContext,
)

from app.ai_module.agents.analysis_validation.models import (
    CandidateFoodFacts,
)

from app.ai_module.agents.analysis_validation.handling_models import (
    ResultHandlingRequest,
)


context = NutritionalContext.model_validate({
    "food_restrictions": {
        "allergies": ["Milk"],
        "avoided_foods": [],
        "unavailable_foods": [],
    },
})

received = ReceivedAgentResult(
    result_id="result_02",
    source_agent="planner",
    payload={
        "status": "success",
        "candidate_food": "Oatmeal",
        "estimated_calories_kcal": 350,
    },
    food_facts=CandidateFoodFacts(
        name="Oatmeal",
        ingredients=["Oats", "Milk"],
        allergens=["Milk"],
        calories_kcal=350,
        data_source="database",
    ),
)

validation_request = AnalysisValidationRequest(
    query="Evaluate the food candidate.",
    nutritional_context=context,
    results=[received],
)

handling_request = ResultHandlingRequest(
    validation_request=validation_request,
)

report = agent.run_with_report(
    handling_request,
)

decision = report.decisions[0]

print(decision.validation_status)
print(decision.usage_status)
print("find_alternative" in decision.actions)
```

Expected output:

```text
blocked
excluded
True
```

The identified allergy conflict prevents the food
candidate from being used.

Additional issues may be present because the
example provides only a partial nutritional
context.

### 13.3. Bayesian Reasoning

```python
context = NutritionalContext.model_validate({
    "goals": {
        "primary_goal": "maintenance",
        "calorie_target_kcal": 2000,
        "protein_target_g": 120,
        "fats_target_g": 60,
        "carbohydrates_target_g": 245,
    },
    "current_consumption": {
        "calories_kcal": 500,
        "protein_g": 30,
        "fats_g": 15,
        "carbohydrates_g": 60,
    },
    "remaining_nutrients": {
        "calories_kcal": 1500,
        "protein_g": 90,
        "fats_g": 45,
        "carbohydrates_g": 185,
    },
    "food_preferences": {
        "preferred_foods": ["Oatmeal"],
    },
    "food_restrictions": {
        "allergies": ["Milk"],
        "avoided_foods": [],
        "unavailable_foods": [],
    },
})

received = ReceivedAgentResult.model_validate({
    "result_id": "result_03",
    "source_agent": "planner",
    "payload": {
        "status": "success",
        "candidate_food": "Oatmeal",
        "estimated_calories_kcal": 350,
    },
    "food_facts": {
        "name": "Oatmeal",
        "ingredients": ["Oats"],
        "allergens": [],
        "calories_kcal": 350,
        "data_source": "database",
    },
    "bayes_requests": [
        {
            "scenario_id": "nutritional_priority",
        },
    ],
})

request = AnalysisValidationRequest(
    query="Evaluate nutritional priorities.",
    nutritional_context=context,
    results=[received],
)

report = agent.run_with_report(
    ResultHandlingRequest(
        validation_request=request,
    ),
)

result = report.validation_result.results[0]

print(result.status)
print(report.decisions[0].usage_status)
print(result.bayes_results[0]["scenario_id"])
```

Expected output:

```text
approved_with_warnings
review_required
nutritional_priority
```

The component executes the requested probabilistic
scenario using supported nutritional evidence.

The probabilistic model limitation warning
requires review of the result.

### 13.4. Cross-result Contradiction

```python
from app.ai_module.agents.analysis_validation.handling_models import (
    ResultComparison,
)


first_result = received.model_copy(deep=True)

first_result.result_id = "result_04"
first_result.bayes_requests = []

second_result = first_result.model_copy(deep=True)

second_result.result_id = "result_05"
second_result.payload["estimated_calories_kcal"] = 500
second_result.food_facts.calories_kcal = 500

comparison = ResultComparison(
    first_result_id="result_04",
    second_result_id="result_05",
    comparison_type="same_food_calories",
    scope_id="example_food_portion",
)

request = ResultHandlingRequest(
    validation_request=AnalysisValidationRequest(
        query="Compare nutritional information.",
        nutritional_context=context,
        results=[
            first_result,
            second_result,
        ],
    ),
    comparisons=[comparison],
)

report = agent.run_with_report(request)

for decision in report.decisions:
    print(
        decision.result_id,
        decision.usage_status,
    )
```

Expected output:

```text
result_04 excluded
result_05 excluded
```

Both results contain internally consistent calorie
values.

However, their explicitly declared relationship
establishes a comparison for the same food portion.

The incompatible calorie values generate a blocking
cross-result contradiction.

### 13.5. JSON Serialization

Validation responses and handling reports can be
serialized using the corresponding Pydantic methods.

```python
from app.ai_module.agents.analysis_validation.handling_models import (
    ResultHandlingReport,
)


serialized_report = report.model_dump_json(
    indent=2,
)

restored_report = ResultHandlingReport.model_validate_json(
    serialized_report,
)

assert restored_report == report
```

Structured serialization supports subsequent
processing and communication between components.

It does not independently implement persistence,
network communication, or orchestration integration.

## 14. Automated Testing

### 14.1. Testing Objectives

The automated testing strategy aims to verify the
functional behavior, structural consistency, reliability,
and internal integration of the Analysis and Validation
Agent.

The testing objectives include:

- Verifying validation input and output contracts.
- Verifying result handling contracts.
- Evaluating valid and invalid agent results.
- Identifying dietary restriction violations.
- Preserving blocking safety conditions.
- Evaluating required and complementary missing information.
- Detecting nutritional inconsistencies.
- Executing supported Bayesian reasoning scenarios.
- Evaluating proposed and applied Bayesian evidence.
- Handling deterministic and probabilistic execution failures.
- Identifying contradictions between related results.
- Verifying operational usage classifications.
- Verifying corrective action selection.
- Preserving individual result independence.
- Verifying structured report serialization.
- Preserving backward compatibility.

### 14.2. Testing Framework

The automated test suite uses the Python standard
library testing framework:

```text
unittest
```

Controlled failures and interaction verification
are implemented using:

```text
unittest.mock
```

The testing implementation does not introduce
additional testing dependencies.

The existing runtime dependencies of the agent
service must nevertheless be installed.

### 14.3. Test Suite Structure

The automated tests are located within the
agent service.

```text
svc-agent/tests/analysis_validation/
├── __init__.py
├── fixtures.py
├── test_validation_models.py
├── test_handling_models.py
├── test_rule_validation.py
├── test_bayesian_validation.py
├── test_direct_validation.py
├── test_result_handler.py
└── test_agent_integration.py
```

| File | Responsibility |
|---|---|
| `__init__.py` | Test package definition. |
| `fixtures.py` | Reusable controlled test data and construction utilities. |
| `test_validation_models.py` | Validation data contract verification. |
| `test_handling_models.py` | Result handling contract verification. |
| `test_rule_validation.py` | Deterministic rule and dietary restriction evaluation. |
| `test_bayesian_validation.py` | Bayesian reasoning and evidence validation. |
| `test_direct_validation.py` | Result integrity, sufficiency, and consistency validation. |
| `test_result_handler.py` | Issue handling, comparisons, and corrective decisions. |
| `test_agent_integration.py` | Internal integration and regression verification. |

### 14.4. Controlled Test Data

The test suite uses synthetic and configurable
test data.

Reusable fixtures provide:

- Consistent nutritional contexts.
- Documentary agent results.
- Normalized planner results.
- Visual identification results.
- Validation requests.
- Individual validation responses.
- Overall validation responses.
- Result handling requests.
- Explicit result comparisons.
- Structured result issues.

Fixture construction uses independent data
structures and deep copies where applicable.

This approach reduces test data duplication
and prevents unintended modification of shared
fixture information.

The supplied nutritional values and food
information are synthetic.

They are not intended to represent actual
user records, verified nutritional databases,
or dietary recommendations.

### 14.5. Default Nutritional Test Context

The default nutritional context represents
a controlled maintenance scenario.

| Nutrient | Target | Current consumption | Remaining quantity |
|---|---:|---:|---:|
| Calories (kcal) | 2000 | 500 | 1500 |
| Protein (g) | 120 | 30 | 90 |
| Fats (g) | 60 | 15 | 45 |
| Carbohydrates (g) | 245 | 60 | 185 |

The default context additionally includes:

- Primary nutritional goal: `maintenance`.
- Preferred food: `Oatmeal`.
- Registered allergy: `Milk`.
- Empty avoided-food collection.
- Empty unavailable-food collection.

Individual test scenarios may override these
values according to their evaluation requirements.

### 14.6. Testing Strategy

The automated test suite combines the following
testing approaches.

#### Contract Testing

Contract tests verify the structural behavior
of validation and result handling models.

These tests evaluate:

- Required fields.
- Supported values.
- Invalid numerical values.
- Identifier consistency.
- Duplicate identifiers.
- Status consistency.
- Restriction priority.
- Action compatibility.
- JSON serialization.

#### Functional Testing

Functional tests verify the behavior of
individual evaluation mechanisms.

These tests execute the applicable validation
and handling logic using controlled inputs.

They evaluate:

- Deterministic dietary restrictions.
- Nutritional goal conditions.
- Information sufficiency.
- Result integrity.
- Individual contradictions.
- Bayesian inference.
- Cross-result comparisons.
- Issue classification.
- Operational decisions.

#### Integration Testing

Integration tests verify the interaction between:

- `AnalysisValidationAgent`
- `RuleEngine`
- `BayesTool`
- `ResultHandler`

The integration tests primarily use the
public execution interfaces:

- `run()`
- `run_with_report()`

These tests verify internal component integration.

They do not represent end-to-end testing of the
complete Kora AI architecture.

#### Regression Testing

Regression tests preserve representative
behaviors implemented during previous
development tasks.

They verify that additional functionality
does not weaken existing validation contracts,
blocking restrictions, or public interfaces.

### 14.7. Real and Simulated Execution

The test suite executes the real deterministic
and probabilistic evaluation mechanisms when
the corresponding scenario requires them.

Controlled mocks are used for specific
conditions, including:

- Deterministic rule evaluation failures.
- Bayesian execution failures.
- Invalid Bayesian responses.
- Inconsistent applied Bayesian evidence.
- Bayesian safety-block propagation.
- Unexpected individual validation exceptions.
- Verification of execution preconditions.
- Verification of public interface interactions.

Mocked failure scenarios verify the behavior
of the receiving component under controlled
conditions.

They do not independently establish that the
simulated condition can occur in every real
execution environment.

### 14.8. Test Execution Requirements

The test suite requires:

- A configured Python environment.
- Installed agent service runtime dependencies.
- Access to the local agent service source code.
- Access to the configured rule catalog.
- Access to the existing probabilistic
  scenario configurations.

The analysis and validation test suite does
not require:

- Running Docker containers.
- Active external databases.
- External LLM requests.
- External API requests.
- Image classification execution.
- Additional testing framework installation.

### 14.9. Executing the Complete Test Suite

Navigate to the agent service directory.

```powershell
cd svc-agent
```

Execute the complete analysis and validation
test suite:

```powershell
python -m unittest discover -s tests/analysis_validation -t . -p "test_*.py" -v
```

For reduced output, execute:

```powershell
python -m unittest discover -s tests/analysis_validation -t . -p "test_*.py" -q
```

The discovery scope is limited to the analysis
and validation test package.

Existing manual tests and unrelated agent
service tests are not included in this command.

### 14.10. Executing Individual Test Modules

Each test module can be executed independently.

#### Validation Data Contracts

```powershell
python -m unittest tests.analysis_validation.test_validation_models -v
```

#### Result Handling Contracts

```powershell
python -m unittest tests.analysis_validation.test_handling_models -v
```

#### Deterministic Rule Evaluation

```powershell
python -m unittest tests.analysis_validation.test_rule_validation -v
```

#### Bayesian Reasoning

```powershell
python -m unittest tests.analysis_validation.test_bayesian_validation -v
```

#### Direct Validation

```powershell
python -m unittest tests.analysis_validation.test_direct_validation -v
```

#### Result Handling

```powershell
python -m unittest tests.analysis_validation.test_result_handler -v
```

#### Agent Integration

```powershell
python -m unittest tests.analysis_validation.test_agent_integration -v
```

### 14.11. Python Syntax Verification

The test package can be compiled independently
to verify Python syntax.

```powershell
python -m compileall -q tests/analysis_validation
```

Successful compilation does not replace
functional test execution.

### 14.12. Test Execution Results

The persistent automated test suite contains
239 test methods distributed across seven
test modules.

The development verification performed for
HU-026-T06 produced the following results.

| Test module | Executed | Passed | Failed |
|---|---:|---:|---:|
| Validation Models | 53 | 53 | 0 |
| Handling Models | 62 | 62 | 0 |
| Rule Validation | 45 | 45 | 0 |
| Bayesian Validation | 16 | 16 | 0 |
| Direct Validation | 24 | 24 | 0 |
| Result Handler | 23 | 23 | 0 |
| Agent Integration | 16 | 16 | 0 |
| **Total** | **239** | **239** | **0** |

Verification date:

```text
2026-12-03
```

The reported test pass rate was:

```text
100%
```

Representative execution summary:

```text
----------------------------------------------------------------------
Ran 239 tests

OK
```

The test pass rate represents successful
execution of the implemented test methods.

It does not represent 100% statement coverage,
branch coverage, or exhaustive verification
of all possible execution conditions.

Several test methods additionally use
`subTest()` to evaluate multiple scenarios.

These scenarios are not counted as separate
test methods in the reported total.

### 14.13. Previous Incremental Verification

During previous implementation tasks,
additional incremental verification scenarios
were executed.

| Task | Incremental checks |
|---|---:|
| HU-026-T04 | 385 |
| HU-026-T05 | 293 |
| **Total** | **678** |

These checks supported the incremental
development of individual validation and
result handling functionality.

They are distinct from the persistent
automated test suite introduced by HU-026-T06.

The 678 incremental checks must not be
interpreted as an additional persistent
test suite or combined with the 239 automated
test methods to produce a coverage metric.

## 15. Test Coverage Matrix

### 15.1. Functional Test Groups

The automated test suite addresses 22
functional test groups.

| ID | Test group | Primary test modules |
|---|---|---|
| PT01 | Validation Data Contracts | Validation Models |
| PT02 | Result Handling Contracts | Handling Models |
| PT03 | Valid Agent Results | Rule Validation, Direct Validation, Agent Integration |
| PT04 | Allergy Restrictions | Rule Validation, Bayesian Validation, Agent Integration |
| PT05 | Food Restrictions | Rule Validation, Agent Integration |
| PT06 | Missing Information | Rule Validation, Direct Validation, Result Handler |
| PT07 | Nutritional Consistency | Direct Validation |
| PT08 | Meal Suitability | Bayesian Validation |
| PT09 | Nutritional Priority | Bayesian Validation, Agent Integration |
| PT10 | Recommendation Confidence | Bayesian Validation |
| PT11 | Bayesian Evidence | Bayesian Validation |
| PT12 | Bayesian Safety | Bayesian Validation, Agent Integration |
| PT13 | Individual Contradictions | Direct Validation, Result Handler |
| PT14 | Cross-result Contradictions | Result Handler, Agent Integration |
| PT15 | Shared Restrictions | Result Handler, Agent Integration |
| PT16 | Execution Errors | Rule Validation, Bayesian Validation, Direct Validation, Result Handler, Agent Integration |
| PT17 | Result Usage | Handling Models, Result Handler, Agent Integration |
| PT18 | Corrective Actions | Handling Models, Result Handler, Agent Integration |
| PT19 | Structured Reports | Handling Models, Result Handler, Agent Integration |
| PT20 | Agent Integration | Agent Integration |
| PT21 | Backward Compatibility | Agent Integration |
| PT22 | Data Isolation | Validation Models, Handling Models, Rule Validation, Bayesian Validation, Direct Validation, Result Handler, Agent Integration |

Each functional test group contains
representative verification scenarios.

The matrix describes functional traceability
rather than instrumented code coverage.

### 15.2. Validation Criteria Traceability

The validation criteria are associated with
the following representative test modules.

| Criterion | Responsibility | Primary test modules |
|---|---|---|
| CV01 | Result Integrity | Direct Validation, Agent Integration |
| CV02 | Safety and Dietary Restrictions | Rule Validation, Bayesian Validation, Agent Integration |
| CV03 | Nutritional Goal Alignment | Rule Validation, Direct Validation, Bayesian Validation |
| CV04 | Food Preferences | Rule Validation, Bayesian Validation |
| CV05 | Information Sufficiency | Direct Validation, Rule Validation, Result Handler |
| CV06 | Information Consistency | Direct Validation, Bayesian Validation, Result Handler, Agent Integration |
| CV07 | Probabilistic Reasoning | Bayesian Validation, Agent Integration |

### 15.3. Representative Acceptance Conditions

| Scenario | Expected behavior |
|---|---|
| Valid documentary result | Approve the structurally valid result. |
| Valid visual identification | Approve the structurally valid result. |
| Valid food candidate | Permit approval when no restrictive condition exists. |
| Registered allergen conflict | Block and exclude the affected result. |
| Avoided food match | Block and exclude the affected result. |
| Unavailable food match | Block and exclude the affected result. |
| Missing indispensable information | Prevent approval and request information. |
| Missing complementary information | Require consideration or review. |
| Inconsistent nutritional context | Prevent approval until the inconsistency is addressed. |
| Valid Bayesian inference | Preserve probabilistic findings and model limitation warnings. |
| Unsupported proposed evidence | Prevent its use as verified evidence. |
| Deterministic safety block | Prevent Bayesian execution for the affected result. |
| Bayesian safety block | Preserve blocking status and exclusion. |
| Invalid Bayesian response | Prevent favorable interpretation of the invalid output. |
| Individual contradiction | Prevent direct use of the affected result. |
| Cross-result contradiction | Exclude the affected related results. |
| Shared qualifying restriction | Preserve the blocking restriction across explicitly related candidates. |
| Insufficient comparison information | Require review unless a more restrictive condition exists. |
| Independent results | Preserve individual operational decisions. |
| Individual execution failure | Preserve processing of unaffected results. |
| Structured response | Preserve identifiers, statuses, findings, and decisions. |

### 15.4. Verification Status

The automated verification performed during
HU-026-T06 confirmed successful execution
of the implemented persistent test suite.

All seven validation criteria are documented
and represented by applicable functional
test scenarios.

The 22 functional test groups are addressed
by representative automated verification.

This verification does not establish
exhaustive correctness of every possible
input, rule configuration, or probabilistic
model configuration.

## 16. Technical Limitations

### 16.1. Supplied Information Dependency

The component depends on the quality,
completeness, and correctness of the
information supplied by its caller.

Structural validation does not independently
verify the factual accuracy of:

- Documentary answers.
- Documentary source records.
- Nutritional values.
- Food ingredients.
- Food allergen declarations.
- Visual predictions.
- User nutritional context.

Incorrect information that is structurally
valid and internally consistent may not
be detected.

### 16.2. Dietary Safety Limitations

Dietary safety checks depend on registered
restrictions and supplied structured food
information.

Normalized textual comparisons do not
provide comprehensive recognition of:

- Ingredient synonyms.
- Food derivatives.
- Hidden ingredients.
- Cross-contamination.
- Manufacturing processes.
- Undeclared allergens.
- Individual clinical conditions.

An approved validation result must not
be interpreted as a clinical safety
certification.

### 16.3. Nutritional Evaluation Limitations

The component evaluates available
nutritional facts and registered targets.

It does not independently calculate
personalized clinical nutritional
requirements.

The existing rule catalog defines the
conditions currently supported by
deterministic evaluation.

The component does not provide exhaustive
nutritional, metabolic, or medical
assessment.

The configured consistency tolerances
are technical comparison thresholds
rather than clinical decision thresholds.

### 16.4. Documentary Validation Limitations

Documentary validation verifies the
availability and basic structure of
answers and source records.

It does not independently:

- Retrieve the referenced documents.
- Verify source authenticity.
- Evaluate source credibility.
- Verify citation accuracy.
- Establish semantic entailment between
  answers and source content.
- Detect every factual contradiction
  in natural-language answers.

### 16.5. Visual Validation Limitations

Visual result validation evaluates
supplied identification structures and
applicable consistency conditions.

It does not execute the image
classification model.

It does not independently verify
whether a predicted food is present
in the originating image.

Visual SVM decision scores must not
be interpreted as calibrated
probabilities.

### 16.6. Probabilistic Model Limitations

Bayesian inference depends on configured
hypotheses, prior probabilities,
conditional likelihoods, and available
evidence.

The validity of the probabilistic output
depends on the quality and suitability
of these configurations.

Relevant limitations include:

- Dependence on predefined probabilistic
  scenarios.
- Dependence on the availability of
  supported evidence.
- Dependence on configured prior and
  conditional probabilities.
- Conditional independence assumptions.
- Absence of independent clinical
  calibration within this component.
- Incomplete semantic verification of
  returned decisions and confidence
  classifications.

The validation component checks structural
properties and applicable evidence
consistency.

It does not independently validate the
scientific correctness of every prior
probability or likelihood configuration.

Bayesian confidence classifications
must not be interpreted as guarantees
of real-world recommendation accuracy.

### 16.7. Evidence Verification Limitations

The validation component only incorporates
supported evidence that can be established
from available information and implemented
verification mechanisms.

Not all possible positive and negative
signals can be established.

The absence of verified evidence does
not necessarily indicate that the
corresponding condition is false.

Additional evidence derivation mechanisms
may be required as the architecture
evolves.

### 16.8. Cross-result Comparison Limitations

Cross-result comparisons depend on
explicit relationships supplied by
the caller.

The component does not independently
verify that:

- Two food results refer to the same
  physical portion.
- Two visual results refer to the
  same originating image.
- Two candidates represent the same
  physical food instance.
- Two matching names represent
  nutritionally equivalent foods.

The current comparison mechanism
does not implement general semantic
entity resolution.

It also does not implement transitive
propagation of restrictions across
multiple related result pairs.

### 16.9. Result Handling Limitations

Result handling communicates operational
decisions and corrective actions.

It does not execute corrective actions
or guarantee that a detected issue
will be resolved.

The component does not independently:

- Request additional information from
  the user.
- Generate alternative food candidates.
- Repeat failed agent evaluations.
- Resolve contradictory external evidence.
- Modify persistent user information.
- Generate the final response.

These responsibilities require
subsequent orchestration or application
logic.

### 16.10. Error Handling Limitations

Unexpected individual validation failures
are converted into structured error
results.

Partially generated validation records
may not be preserved when an unexpected
exception interrupts the individual
validation process.

Invalid or unsuccessful Bayesian outputs
may remain in the raw output collection
for traceability.

Consumers must not interpret the
presence of a raw Bayesian output
as confirmation of valid inference.

### 16.11. Architectural Integration Limitations

The current implementation provides
the internal validation and result
handling components.

It does not yet establish complete
integration with:

- The general LangGraph orchestration
  workflow.
- Native output adapters for all
  originating agents.
- Final natural-language response
  generation.
- External microservice communication.
- Persistent validation history.
- Automatic execution of corrective
  actions.

The component must be explicitly
invoked by its caller.

### 16.12. Testing Limitations

The persistent automated suite
evaluates representative functional
scenarios using controlled data.

The verification does not include:

- Instrumented statement coverage.
- Instrumented branch coverage.
- Exhaustive input-space exploration.
- Comprehensive property-based testing.
- Load testing.
- Concurrent execution testing.
- Performance benchmarking.
- External service integration testing.
- Full-system end-to-end testing.
- Clinical or nutritional outcome
  validation.
- Independent statistical calibration
  of probabilistic models.

The successful execution of all
239 test methods demonstrates that
the implemented assertions passed
during the reported development
verification.

It does not constitute proof that
the component is free of defects.

## 17. Future Integration Considerations

The following considerations identify
potential development requirements
for subsequent integration stages.

They do not represent functionality
already implemented by HU-026.

### 17.1. Agent Output Normalization

Define explicit adapters to transform
native specialized agent outputs into
the structured `ReceivedAgentResult`
representation.

The adapters should preserve:

- Result identifiers.
- Originating agent information.
- Original execution conditions.
- Relevant structured food facts.
- Applicable Bayesian requests.
- Available evidence provenance.

### 17.2. General Agent Orchestration

Integrate the validation component
into the general agent execution
workflow when appropriate.

The orchestration layer should
determine:

- When validation must be executed.
- Which results must be validated.
- Which nutritional context must
  be supplied.
- Which results require explicit
  comparison relationships.
- How operational decisions influence
  subsequent processing.

### 17.3. Result Consumption Policy

Subsequent processing components
should respect operational usage
classifications.

Recommended consumption behavior:

| Usage status | Recommended handling |
|---|---|
| `usable` | Permit direct use within the applicable processing context. |
| `review_required` | Perform the applicable review or corrective process before unrestricted use. |
| `excluded` | Prevent direct use of the affected result. |

Consumers should not rely exclusively
on the overall validation status.

They should evaluate individual
handling decisions and associated
issues.

### 17.4. Corrective Action Execution

Future orchestration mechanisms may
define how corrective actions are
executed.

Potential responsibilities include:

- Collecting missing information.
- Reviewing uncertain results.
- Resolving contradictory evidence.
- Repeating qualifying failed
  evaluations.
- Searching for alternative food
  candidates.

Corrective actions should remain
traceable to the corresponding
issues and affected results.

### 17.5. Comparison Scope Management

Future integration should establish
how comparison scopes are created
and verified.

This may require explicit identifiers
for:

- Physical food portions.
- Food candidate instances.
- Image inputs.
- Nutritional data records.
- Related evaluation contexts.

Comparison relationships should be
created only when their semantic
correspondence can be supported.

### 17.6. Rule Catalog Evolution

Future rule catalog changes should
preserve compatibility with:

- Validation criteria mappings.
- Finding code interpretation.
- Restriction classification.
- Operational usage decisions.
- Corrective action selection.

New or modified rules should include
corresponding automated regression
tests.

### 17.7. Probabilistic Model Evolution

Future probabilistic development
may include:

- Additional reasoning scenarios.
- Improved evidence derivation.
- Review of prior probabilities.
- Review of conditional likelihoods.
- Statistical calibration.
- Expanded decision validation.
- Additional uncertainty evaluation.

Changes to probabilistic models
should preserve deterministic
safety priority.

### 17.8. Observability and Persistence

Future architectural integration
may establish mechanisms for
recording validation activity.

Potential information includes:

- Validation request identifiers.
- Evaluation timestamps.
- Originating components.
- Individual validation statuses.
- Handling decisions.
- Relevant issue codes.
- Evaluation errors.

Any persistence implementation
should respect the architecture's
service boundaries and applicable
data protection requirements.

### 17.9. Testing Evolution

The persistent test suite should
be extended when new validation
or integration functionality is
introduced.

Potential verification improvements
include:

- Automated CI execution.
- Statement and branch coverage
  measurement.
- Additional boundary-value testing.
- Property-based testing.
- Performance evaluation.
- Concurrency testing.
- Integration adapter verification.
- Orchestration integration tests.
- End-to-end verification.

## 18. Implementation Summary

The Analysis and Validation Agent
provides a structured evaluation
mechanism for results received
within the Kora AI architecture.

Its current implementation includes:

- Structured validation contracts.
- Seven documented validation criteria.
- Individual result integrity checks.
- Deterministic dietary restriction
  evaluation.
- Nutritional consistency validation.
- Information sufficiency evaluation.
- Three supported Bayesian reasoning
  scenarios.
- Bayesian evidence preparation and
  output validation.
- Individual validation status
  determination.
- Structured issue classification.
- Explicit cross-result comparisons.
- Operational usage classification.
- Corrective action communication.
- Structured result handling reports.
- Internal integration and regression
  verification.

The persistent automated test suite
contains 239 test methods distributed
across seven test modules.

All 239 test methods passed during
the reported development verification
for HU-026-T06.

The testing implementation does not
introduce additional testing
dependencies.

The original `run()` interface
remains available, while
`run_with_report()` provides
combined validation and operational
result handling.

The component is available for
subsequent architectural integration.

Its current verification scope is
limited to the internal validation
and result handling mechanisms
described in this document.