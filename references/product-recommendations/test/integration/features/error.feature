@error
Feature: API proxy error handling
    As API administrator
    I want to ensure invalid paths are caught
    So I can respond appropriately.

	@get-foo
    Scenario: Verify the Open API Spec is returned
        Given I set X-APIKey header to `clientId`
        When I GET /foo
        Then response code should not be 200
        And response header Content-Type should be application/json

    @invalid-userid-sqli
    Scenario: Reject SQL injection attempt in x-userid header
        Given I set X-APIKey header to `clientId`
        And I set x-userid header to ' OR '1'='1
        When I GET /products
        Then response code should be 400
        And response header Content-Type should be application/json

    @invalid-userid-jsoni
    Scenario: Reject JSON injection attempt in x-userid header
        Given I set X-APIKey header to `clientId`
        And I set x-userid header to 123","useLegacySql":true,"x":"
        When I GET /products
        Then response code should be 400
        And response header Content-Type should be application/json
