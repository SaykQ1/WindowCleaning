// Online (Epic Online Services) for Window Cleaning Co-op. The only gameplay-facing C++ in the project (CLAUDE.md):
// everything here is exposed to Blueprint, menus and game flow stay in Blueprint.
//
// Backend: UE Online Services v2 + OnlineServicesEOSGS (EOS Game Services / EOS Connect, no Epic account).
// Step 1 (this file): login. Development login = EOS Device ID (anonymous, per machine); the release login will be a
// Steam session ticket through the same EOS Connect path (docs/decisions.md, 2026-11-08).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "WCOnlineSubsystem.generated.h"

UENUM(BlueprintType)
enum class EWCLoginState : uint8
{
	LoggedOut,
	LoggingIn,
	LoggedIn,
	Failed
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FWCOnLoginComplete, bool, bSuccess, const FString&, Error);

UCLASS()
class WINDOWCLEANING_API UWCOnlineSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** Logs the first local player in to EOS (device id). Fires OnLoginComplete. Safe to call again after a failure. */
	UFUNCTION(BlueprintCallable, Category = "Online")
	void Login();

	UFUNCTION(BlueprintPure, Category = "Online")
	EWCLoginState GetLoginState() const { return LoginState; }

	/** EOS product user id of the logged-in local player (empty when logged out). */
	UFUNCTION(BlueprintPure, Category = "Online")
	FString GetLocalUserId() const { return LocalUserId; }

	UPROPERTY(BlueprintAssignable, Category = "Online")
	FWCOnLoginComplete OnLoginComplete;

private:
	void CreateDeviceIdThenLogin();
	void LoginWithDeviceId();
	void FinishLogin(bool bSuccess, const FString& Error);

	EWCLoginState LoginState = EWCLoginState::LoggedOut;
	FString LocalUserId;
};
