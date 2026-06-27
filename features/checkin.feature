# HabitFlow Coach — BDD Feature: Daily Check-in (Flow 1)

Feature: Daily habit check-in
  As a user
  I want to register my daily habits quickly
  So that the system can track my progress over time

  Background:
    Given a registered user "maria" with consent for data storage
    And the following habits configured:
      | habit_id  | name      | category    |
      | exercise  | Exercício | exercise    |
      | water     | Água      | nutrition   |
      | sleep     | Sono      | sleep       |

  Scenario: T01 — Simple boolean check-in
    When maria submits a check-in with:
      | habit_id | value |
      | water    | true  |
    Then the response status should be "saved"
    And the confidence should be at least 0.95
    And the processing time should be under 500 milliseconds

  Scenario: T02 — Free-text metric extraction
    When maria submits a check-in with:
      | habit_id | value | note              |
      | water    | true  | Bebi 2L de água   |
    Then the extracted metrics should include "water_liters" equal to 2
    And the confidence should be at least 0.85

  Scenario: T03 — Exercise distance extraction
    When maria submits a check-in with:
      | habit_id | value | note                    |
      | exercise | true  | Corri 5km em 32 minutos |
    Then the extracted metrics should include "distance_km" equal to 5
    And the extracted metrics should include "duration_min" equal to 32

  Scenario: T04 — Low confidence requires confirmation
    When maria submits a check-in with:
      | habit_id | value | note                         |
      | exercise | true  | Fiz algo de exercício hoje   |
    Then requires_confirmation should be true
    And the confidence should be below 0.85

  Scenario: T05 — Missing consent is rejected
    When maria submits a check-in without data storage consent
    Then the response should be an error with code "CONSENT_REQUIRED"

  Scenario: T06 — Invalid input without user_id
    When an anonymous request submits a check-in
    Then the response should be an error with code "INVALID_INPUT"
