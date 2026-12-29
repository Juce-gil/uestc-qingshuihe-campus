using UnrealBuildTool;
public class QingCampusTarget : TargetRules
{
    public QingCampusTarget(TargetInfo Target) : base(Target)
    {
        Type=TargetType.Game;
        DefaultBuildSettings=BuildSettingsVersion.V5;
        IncludeOrderVersion=EngineIncludeOrderVersion.Unreal5_5;
        ExtraModuleNames.Add("QingCampus");
    }
}