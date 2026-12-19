// Online (Epic Online Services) for Window Cleaning Co-op. The only gameplay-facing C++ in the project (CLAUDE.md):
// everything here is exposed to Blueprint, menus and game flow stay in Blueprint.
//
// Backend: UE Online Services v2 + OnlineServicesEOSGS (EOS Game Services / EOS Connect, no Epic account).
// O1: login. Development login = EOS Device ID (anonymous, per machine); the release login will be a Steam session
//     ticket through the same EOS Connect path (docs/decisions.md, 2026-11-08).
// O2: sessions. Host = public EOS session carrying a 6-character join code, then the map opens as a listen server on
//     the EOS P2P net driver. Join = search by code (or list all), join the session, travel to the host's EOS address.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Online/CoreOnline.h"
#include "WCOnlineSubsystem.generated.h"

UENUM(BlueprintType)
enum class EWCLoginState : uint8
{
	LoggedOut,
	LoggingIn,
	LoggedIn,
	Failed
};

/** One session found by FindSessions (index into the last search). */
USTRUCT(BlueprintType)
struct FWCSessionResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Online")
	int32 Index = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Online")
	FString JoinCode;

	UPROPERTY(BlueprintReadOnly, Category = "Online")
	int32 Players = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Online")
	int32 MaxPlayers = 0;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FWCOnLoginComplete, bool, bSuccess, const FString&, Error);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FWCOnHostComplete, bool, bSuccess, const FString&, JoinCode, const FString&, Error);
// Count only (not the rows): Blueprint custom events cannot take array parameters; read them with GetFoundSessions().
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FWCOnFindComplete, bool, bSuccess, int32, Count, const FString&, Error);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FWCOnJoinComplete, bool, bSuccess, const FString&, Error);

UCLASS()
class WINDOWCLEANING_API UWCOnlineSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	// ------------------------------------------------------------------ login (O1)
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

	// ------------------------------------------------------------------ sessions (O2)
	/** Creates a public EOS session with a fresh join code, then opens MapPath as a listen server. Needs a login. */
	UFUNCTION(BlueprintCallable, Category = "Online")
	void HostSession(const FString& MapPath = TEXT("/Game/WindowCleaning/Maps/L_P0_Facade"), int32 MaxPlayers = 8);

	/** Searches open sessions. Code empty = every open session (up to 20), otherwise only the one with that code. */
	UFUNCTION(BlueprintCallable, Category = "Online")
	void FindSessions(const FString& JoinCode);

	/** Joins result Index of the last FindSessions and travels to its host. */
	UFUNCTION(BlueprintCallable, Category = "Online")
	void JoinFoundSession(int32 Index);

	/** Find by code + join the match in one call (what the "Join" box of the menu uses). */
	UFUNCTION(BlueprintCallable, Category = "Online")
	void JoinByCode(const FString& JoinCode);

	/** Leaves (host: destroys) the current session. Call when going back to the menu. */
	UFUNCTION(BlueprintCallable, Category = "Online")
	void LeaveSession();

	/** Join code of the session this machine is in (empty when none). */
	UFUNCTION(BlueprintPure, Category = "Online")
	FString GetJoinCode() const { return CurrentJoinCode; }

	/** Rows of the last FindSessions (what OnFindComplete reported). */
	UFUNCTION(BlueprintPure, Category = "Online")
	TArray<FWCSessionResult> GetFoundSessions() const { return FoundResults; }

	UFUNCTION(BlueprintPure, Category = "Online")
	bool IsInSession() const { return bInSession; }

	UPROPERTY(BlueprintAssignable, Category = "Online")
	FWCOnHostComplete OnHostComplete;

	UPROPERTY(BlueprintAssignable, Category = "Online")
	FWCOnFindComplete OnFindComplete;

	UPROPERTY(BlueprintAssignable, Category = "Online")
	FWCOnJoinComplete OnJoinComplete;

	/** C++ only: runs Then once logged in (logs in first if needed). Used by the wc.* test console commands. */
	void RunLoggedIn(TFunction<void()> Then);

private:
	TArray<TFunction<void()>> AfterLogin;
	void CreateDeviceIdThenLogin();
	void LoginWithDeviceId();
	void FinishLogin(bool bSuccess, const FString& Error);

	void RunFind(const FString& JoinCode, TFunction<void(bool, const FString&)> Then);
	void FinishJoin(bool bSuccess, const FString& Error);
	static FString MakeJoinCode();

	EWCLoginState LoginState = EWCLoginState::LoggedOut;
	FString LocalUserId;
	UE::Online::FAccountId LocalAccountId;

	FString CurrentJoinCode;
	bool bInSession = false;
	/** LAN fallback session (no EOS): hosted / joined by IP, nothing to leave on EOS. */
	bool bLanSession = false;
	TArray<UE::Online::FOnlineSessionId> FoundSessionIds;
	TArray<FWCSessionResult> FoundResults;
};
