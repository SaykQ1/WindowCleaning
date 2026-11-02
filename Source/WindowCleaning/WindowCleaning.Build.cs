using UnrealBuildTool;

public class WindowCleaning : ModuleRules
{
	public WindowCleaning(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput" });

		// Online (EOS) code is the only C++ in this project; dependencies are added when the online subsystem is written.
	}
}
