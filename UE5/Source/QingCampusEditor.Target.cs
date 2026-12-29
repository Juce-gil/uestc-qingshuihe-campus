using UnrealBuildTool;
public class QingCampusEditorTarget : TargetRules
{
    public QingCampusEditorTarget(TargetInfo Target) : base(Target)
    {
        Type=TargetType.Editor;
        DefaultBuildSettings=BuildSettingsVersion.V5;
        IncludeOrderVersion=EngineIncludeOrderVersion.Unreal5_5;
        ExtraModuleNames.Add("QingCampus");
    }
}