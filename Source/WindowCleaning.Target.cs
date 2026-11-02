using UnrealBuildTool;

public class WindowCleaningTarget : TargetRules
{
	public WindowCleaningTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("WindowCleaning");
	}
}
