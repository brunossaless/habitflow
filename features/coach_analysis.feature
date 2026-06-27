# HabitFlow Coach — BDD Feature: Weekly Coach Analysis (Flow 2)

Feature: Weekly coach analysis
  As a user
  I want personalized feedback based on my habit history
  So that I can improve my routines with actionable suggestions

  Background:
    Given a registered user "maria" with 14 days of habit history
    And consent for automated processing is enabled

  Scenario: T07 — Pattern detection in sleep and exercise
    Given maria slept less than 6 hours on 3 of the last 4 Tuesdays
    And maria skipped exercise on those same days
    When the coach analyzes the last 7 days
    Then the response should contain at least 1 insight
    And an insight should mention sleep and exercise correlation
    And the insight confidence should be at least 0.85

  Scenario: T08 — Actionable suggestion generated
    When the coach analyzes the last 7 days
    Then the response should contain at least 1 suggestion
    And each suggestion should include a reasoning field
    And the processing time should be under 5000 milliseconds

  Scenario: T09 — Guardian approves safe suggestions
    When the coach suggests "Antecipar horário de dormir em 30min"
    Then guardian_approved should be true
    And risk_score should be below 0.3

  Scenario: T10 — Insufficient data fallback
    Given maria has only 1 day of habit history
    When the coach analyzes the last 7 days
    Then the response should indicate insufficient data
    And suggestions should be empty or generic encouragement only

  Scenario: T11 — Missing automation consent
    Given maria has revoked automated processing consent
    When the coach analysis is requested
    Then the response should be an error with code "CONSENT_REQUIRED"
