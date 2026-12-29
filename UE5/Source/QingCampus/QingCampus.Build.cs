using UnrealBuildTool;
public class QingCampus : ModuleRules
{
    public QingCampus(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new [] { "Core", "CoreUObject", "Engine", "InputCore" });
        PrivateDependencyModuleNames.AddRange(new [] { "Slate", "SlateCore", "Json", "Projects", "ApplicationCore", "RenderCore", "RHI" });
    }
}