using UnrealBuildTool;

public class WindowCleaning : ModuleRules
{
	public WindowCleaning(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput" });

		// Online (EOS) code is the only C++ in this project (WCOnlineSubsystem): Online Services v2 + EOS Game Services.
		PrivateDependencyModuleNames.AddRange(new string[] {
			"CoreOnline", "OnlineServicesInterface", "OnlineServicesCommon", "OnlineServicesEpicCommon", "EOSShared", "EOSSDK", "Sockets"
		});
	}
}
