from ai_lifecycle.domain_contract import (
    PluginCapability,
    PluginMetadata,
    ValidationInput,
    ValidationOutput,
)


class ValidationOnlyDemoPlugin:
    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            plugin_id="validation-only-demo",
            name="Validation Only Demo Plugin",
            version="1.0.0",
            domain_type="test",
            capabilities=frozenset(
                {
                    PluginCapability.VALIDATION,
                }
            ),
        )

    def validate(
        self,
        input: ValidationInput,
    ) -> ValidationOutput:
        return ValidationOutput(
            valid=True,
            violations=(),
            warnings=(),
            summary="Deterministic validation-only plugin passed.",
            output_metadata={
                "fake": True,
            },
        )


plugin = ValidationOnlyDemoPlugin()
