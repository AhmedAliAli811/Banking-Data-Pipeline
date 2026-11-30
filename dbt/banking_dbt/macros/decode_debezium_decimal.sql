
{% macro decode_debezium_decimal(value_expr, scale=4) %}

    CASE
        WHEN {{ value_expr }} IS NULL THEN NULL

        -- New events: decimal strings
        WHEN TRY_TO_DECIMAL(
            TO_VARCHAR({{ value_expr }}),
            38,
            {{ scale }}
        ) IS NOT NULL
        THEN TRY_TO_DECIMAL(
            TO_VARCHAR({{ value_expr }}),
            38,
            {{ scale }}
        )

        -- Historical events: Base64-encoded signed integers
        ELSE
            (
                TO_DECIMAL(
                    HEX_ENCODE(
                        TO_BINARY(
                            TO_VARCHAR({{ value_expr }}),
                            'BASE64'
                        )
                    ),
                    REPEAT(
                        'X',
                        LENGTH(
                            HEX_ENCODE(
                                TO_BINARY(
                                    TO_VARCHAR({{ value_expr }}),
                                    'BASE64'
                                )
                            )
                        )
                    )
                )
                -
                IFF(
                    TRY_TO_NUMBER(
                        SUBSTR(
                            HEX_ENCODE(
                                TO_BINARY(
                                    TO_VARCHAR({{ value_expr }}),
                                    'BASE64'
                                )
                            ),
                            1,
                            1
                        ),
                        'X'
                    ) >= 8,
                    POWER(
                        2,
                        4 * LENGTH(
                            HEX_ENCODE(
                                TO_BINARY(
                                    TO_VARCHAR({{ value_expr }}),
                                    'BASE64'
                                )
                            )
                        )
                    ),
                    0
                )
            ) / POWER(10, {{ scale }})

    END

{% endmacro %}
