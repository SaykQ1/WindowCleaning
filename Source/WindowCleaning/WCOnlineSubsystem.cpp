#include "WCOnlineSubsystem.h"

#include "Online/OnlineServices.h"
#include "Online/Auth.h"
#include "Online/Sessions.h"
#include "Online/OnlineServicesEpicCommon.h"
#include "IEOSSDKManager.h"
#include "eos_sdk.h"
#include "eos_connect.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "SocketSubsystem.h"
#include "IPAddress.h"

DEFINE_LOG_CATEGORY_STATIC(LogWCOnline, Log, All);

using namespace UE::Online;

namespace
{
	const FName SessionName(TEXT("GameSession"));
	const FSchemaAttributeId JoinCodeKey(TEXT("JOINCODE"));
	// every session we host carries GAME = "wc": the "list all" search filters on it (EOS rejects an empty search)
	const FSchemaAttributeId GameKey(TEXT("GAME"));
	const FString GameValue(TEXT("wc"));

	/** Leaves (destroys, if we own it) whatever session this account still has under SessionName, then runs Then.
	 *  A stopped PIE / crashed game leaves the EOS session open, and the next CreateSession / JoinSession then fails
	 *  with invalid_state. Errors (nothing to leave) are ignored. */
	void LeaveStaleThen(const TSharedPtr<IOnlineServices>& Services, const FAccountId& AccountId, TFunction<void()> Then)
	{
		FLeaveSession::Params Params;
		Params.LocalAccountId = AccountId;
		Params.SessionName = SessionName;
		Params.bDestroySession = true;
		Services->GetSessionsInterface()->LeaveSession(MoveTemp(Params)).OnComplete([Then](const TOnlineResult<FLeaveSession>&)
		{
			Then();
		});
	}

	TSharedPtr<IOnlineServices> EpicServices()
	{
		return GetServices(EOnlineServices::Epic);
	}

	/** LAN fallback (no EOS credentials on this machine): this PC's LAN IPv4, shown as the "code" to join with. */
	FString LocalLanAddress()
	{
		if (ISocketSubsystem* Sockets = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM))
		{
			bool bCanBind = false;
			TSharedRef<FInternetAddr> Addr = Sockets->GetLocalHostAddr(*GLog, bCanBind);
			if (Addr->IsValid())
			{
				return Addr->ToString(false);
			}
		}
		return TEXT("127.0.0.1");
	}

	/** True when the join box holds an IPv4 address (optionally :port) instead of a 6-letter EOS code. */
	bool LooksLikeIpAddress(const FString& Text)
	{
		FString Host = Text;
		FString Port;
		Text.Split(TEXT(":"), &Host, &Port);
		TArray<FString> Parts;
		Host.ParseIntoArray(Parts, TEXT("."), false);
		if (Parts.Num() != 4)
		{
			return false;
		}
		for (const FString& Part : Parts)
		{
			if (Part.IsEmpty() || Part.Len() > 3 || !Part.IsNumeric())
			{
				return false;
			}
		}
		return Port.IsEmpty() || Port.IsNumeric();
	}

	/** Context for the EOS C callback of EOS_Connect_CreateDeviceId (weak, the subsystem may be gone by then). */
	struct FCreateDeviceIdContext
	{
		TWeakObjectPtr<UWCOnlineSubsystem> Owner;
		TFunction<void(UWCOnlineSubsystem*, EOS_EResult)> Done;
	};

	void EOS_CALL OnCreateDeviceId(const EOS_Connect_CreateDeviceIdCallbackInfo* Data)
	{
		FCreateDeviceIdContext* Ctx = static_cast<FCreateDeviceIdContext*>(Data->ClientData);
		if (UWCOnlineSubsystem* Owner = Ctx->Owner.Get())
		{
			Ctx->Done(Owner, Data->ResultCode);
		}
		delete Ctx;
	}
}

// ====================================================================== login (O1)

void UWCOnlineSubsystem::Login()
{
	if (LoginState == EWCLoginState::LoggingIn || LoginState == EWCLoginState::LoggedIn)
	{
		if (LoginState == EWCLoginState::LoggedIn)
		{
			OnLoginComplete.Broadcast(true, FString());
		}
		return;
	}
	LoginState = EWCLoginState::LoggingIn;
	CreateDeviceIdThenLogin();
}

void UWCOnlineSubsystem::CreateDeviceIdThenLogin()
{
	// A device id is an anonymous EOS credential stored on this machine. Creating it again reports
	// EOS_DuplicateNotAllowed, which simply means it already exists.
	TSharedPtr<IOnlineServices> Services = EpicServices();
	if (!Services)
	{
		FinishLogin(false, TEXT("Epic online unavailable - LAN mode: Host here, friends join with your crew code (top right in game)"));
		return;
	}
	TSharedPtr<FOnlineServicesEpicCommon> Epic = StaticCastSharedPtr<FOnlineServicesEpicCommon>(Services);
	IEOSPlatformHandlePtr Platform = Epic->GetEOSPlatformHandle();
	if (!Platform)
	{
		FinishLogin(false, TEXT("No EOS platform (ClientId / ClientSecret missing) - LAN mode: Host here, friends join with your crew code (top right in game)"));
		return;
	}
	EOS_HConnect Connect = EOS_Platform_GetConnectInterface(*Platform);

	EOS_Connect_CreateDeviceIdOptions Options = {};
	Options.ApiVersion = EOS_CONNECT_CREATEDEVICEID_API_LATEST;
	Options.DeviceModel = "PC";

	FCreateDeviceIdContext* Ctx = new FCreateDeviceIdContext{ this, [](UWCOnlineSubsystem* Self, EOS_EResult Result)
	{
		if (Result == EOS_EResult::EOS_Success || Result == EOS_EResult::EOS_DuplicateNotAllowed)
		{
			Self->LoginWithDeviceId();
		}
		else
		{
			Self->FinishLogin(false, FString::Printf(TEXT("CreateDeviceId failed: %s"), UTF8_TO_TCHAR(EOS_EResult_ToString(Result))));
		}
	} };
	EOS_Connect_CreateDeviceId(Connect, &Options, Ctx, &OnCreateDeviceId);
}

void UWCOnlineSubsystem::LoginWithDeviceId()
{
	TSharedPtr<IOnlineServices> Services = EpicServices();
	if (!Services)
	{
		FinishLogin(false, TEXT("Epic online services went away"));
		return;
	}
	FAuthLogin::Params Params;
	Params.PlatformUserId = FPlatformMisc::GetPlatformUserForUserIndex(0);
	Params.CredentialsType = LoginCredentialsType::ExternalAuth;
	Params.CredentialsToken.Emplace<FExternalAuthToken>(FExternalAuthToken{ ExternalLoginType::DeviceIdAccessToken, FString() });

	TWeakObjectPtr<UWCOnlineSubsystem> WeakThis(this);
	Services->GetAuthInterface()->Login(MoveTemp(Params)).OnComplete([WeakThis](const TOnlineResult<FAuthLogin>& Result)
	{
		UWCOnlineSubsystem* Self = WeakThis.Get();
		if (!Self)
		{
			return;
		}
		if (Result.IsOk())
		{
			Self->LocalAccountId = Result.GetOkValue().AccountInfo->AccountId;
			Self->LocalUserId = ToLogString(Self->LocalAccountId);
			Self->FinishLogin(true, FString());
		}
		else
		{
			Self->FinishLogin(false, Result.GetErrorValue().GetLogString());
		}
	});
}

void UWCOnlineSubsystem::FinishLogin(bool bSuccess, const FString& Error)
{
	LoginState = bSuccess ? EWCLoginState::LoggedIn : EWCLoginState::Failed;
	if (bSuccess)
	{
		UE_LOG(LogWCOnline, Log, TEXT("EOS login ok: %s"), *LocalUserId);
	}
	else
	{
		UE_LOG(LogWCOnline, Warning, TEXT("EOS login failed: %s"), *Error);
	}
	OnLoginComplete.Broadcast(bSuccess, Error);
	TArray<TFunction<void()>> Pending = MoveTemp(AfterLogin);
	AfterLogin.Reset();
	if (bSuccess)
	{
		for (TFunction<void()>& Fn : Pending)
		{
			Fn();
		}
	}
}

void UWCOnlineSubsystem::RunLoggedIn(TFunction<void()> Then)
{
	if (LoginState == EWCLoginState::LoggedIn)
	{
		Then();
		return;
	}
	AfterLogin.Add(MoveTemp(Then));
	Login();
}

// ====================================================================== sessions (O2)

FString UWCOnlineSubsystem::MakeJoinCode()
{
	// no 0/O, 1/I/L: easy to read out loud and type
	static const TCHAR Alphabet[] = TEXT("ABCDEFGHJKMNPQRSTUVWXYZ23456789");
	const int32 N = UE_ARRAY_COUNT(Alphabet) - 1;
	FString Code;
	for (int32 i = 0; i < 6; ++i)
	{
		Code.AppendChar(Alphabet[FMath::RandRange(0, N - 1)]);
	}
	return Code;
}

void UWCOnlineSubsystem::HostSession(const FString& MapPath, int32 MaxPlayers)
{
	TSharedPtr<IOnlineServices> Services = EpicServices();
	if (LoginState == EWCLoginState::LoggingIn && Services)
	{
		OnHostComplete.Broadcast(false, FString(), TEXT("Still logging in, try again in a moment"));
		return;
	}
	if (LoginState != EWCLoginState::LoggedIn || !Services)
	{
		// LAN fallback: no EOS (no Client ID / Secret on this machine) -> plain listen server on the IP net driver.
		// Friends on the same network join by typing this PC's IP address into the join box.
		const FString Address = LocalLanAddress();
		bLanSession = true;
		bInSession = true;
		CurrentJoinCode = Address;
		UE_LOG(LogWCOnline, Log, TEXT("EOS unavailable: hosting LAN game on %s, opening %s as listen server"), *Address, *MapPath);
		OnHostComplete.Broadcast(true, Address, FString());
		UGameplayStatics::OpenLevel(GetGameInstance(), FName(*MapPath), true, TEXT("listen"));
		return;
	}
	const FString Code = MakeJoinCode();

	FCreateSession::Params Params;
	Params.LocalAccountId = LocalAccountId;
	Params.SessionName = SessionName;
	Params.bPresenceEnabled = true;
	Params.SessionSettings.SchemaName = FName(TEXT("GameSession"));
	Params.SessionSettings.NumMaxConnections = FMath::Clamp(MaxPlayers, 1, 8);
	Params.SessionSettings.JoinPolicy = ESessionJoinPolicy::Public;
	Params.SessionSettings.bAllowNewMembers = true;
	FCustomSessionSetting CodeSetting;
	CodeSetting.Data = FSchemaVariant(Code);
	CodeSetting.Visibility = ESchemaAttributeVisibility::Public;
	Params.SessionSettings.CustomSettings.Add(JoinCodeKey, CodeSetting);
	FCustomSessionSetting GameSetting;
	GameSetting.Data = FSchemaVariant(GameValue);
	GameSetting.Visibility = ESchemaAttributeVisibility::Public;
	Params.SessionSettings.CustomSettings.Add(GameKey, GameSetting);

	TWeakObjectPtr<UWCOnlineSubsystem> WeakThis(this);
	LeaveStaleThen(Services, LocalAccountId, [Services, Params = MoveTemp(Params), WeakThis, Code, MapPath]() mutable
	{
	Services->GetSessionsInterface()->CreateSession(MoveTemp(Params)).OnComplete([WeakThis, Code, MapPath](const TOnlineResult<FCreateSession>& Result)
	{
		UWCOnlineSubsystem* Self = WeakThis.Get();
		if (!Self)
		{
			return;
		}
		if (Result.IsError())
		{
			const FString Error = Result.GetErrorValue().GetLogString();
			UE_LOG(LogWCOnline, Warning, TEXT("CreateSession failed: %s"), *Error);
			Self->OnHostComplete.Broadcast(false, FString(), Error);
			return;
		}
		Self->bInSession = true;
		Self->CurrentJoinCode = Code;
		UE_LOG(LogWCOnline, Log, TEXT("Session hosted, join code %s, opening %s as listen server"), *Code, *MapPath);
		Self->OnHostComplete.Broadcast(true, Code, FString());
		// listen server on the GameNetDriver = NetDriverEOS (P2P): clients reach us by our EOS product user id
		UGameplayStatics::OpenLevel(Self->GetGameInstance(), FName(*MapPath), true, TEXT("listen"));
	});
	});
}

void UWCOnlineSubsystem::RunFind(const FString& JoinCode, TFunction<void(bool, const FString&)> Then)
{
	TSharedPtr<IOnlineServices> Services = EpicServices();
	if (LoginState != EWCLoginState::LoggedIn || !Services)
	{
		Then(false, TEXT("Not logged in"));
		return;
	}
	FFindSessions::Params Params;
	Params.LocalAccountId = LocalAccountId;
	Params.MaxResults = 20;
	const FString Code = JoinCode.TrimStartAndEnd().ToUpper();
	if (!Code.IsEmpty())
	{
		FFindSessionsSearchFilter Filter;
		Filter.Key = JoinCodeKey;
		Filter.ComparisonOp = ESchemaAttributeComparisonOp::Equals;
		Filter.Value = FSchemaVariant(Code);
		Params.Filters.Add(Filter);
	}
	else
	{
		FFindSessionsSearchFilter Filter;
		Filter.Key = GameKey;
		Filter.ComparisonOp = ESchemaAttributeComparisonOp::Equals;
		Filter.Value = FSchemaVariant(GameValue);
		Params.Filters.Add(Filter);
	}

	TWeakObjectPtr<UWCOnlineSubsystem> WeakThis(this);
	Services->GetSessionsInterface()->FindSessions(MoveTemp(Params)).OnComplete([WeakThis, Then](const TOnlineResult<FFindSessions>& Result)
	{
		UWCOnlineSubsystem* Self = WeakThis.Get();
		if (!Self)
		{
			return;
		}
		Self->FoundSessionIds.Reset();
		Self->FoundResults.Reset();
		if (Result.IsError())
		{
			Then(false, Result.GetErrorValue().GetLogString());
			return;
		}
		TSharedPtr<IOnlineServices> Svc = EpicServices();
		for (const FOnlineSessionId& Id : Result.GetOkValue().FoundSessionIds)
		{
			TOnlineResult<FGetSessionById> Got = Svc ? Svc->GetSessionsInterface()->GetSessionById({ Id }) : TOnlineResult<FGetSessionById>(Errors::NotFound());
			if (Got.IsError())
			{
				continue;
			}
			const TSharedRef<const ISession> Session = Got.GetOkValue().Session;
			const FSessionSettings& Settings = Session->GetSessionSettings();
			FWCSessionResult Row;
			Row.Index = Self->FoundResults.Num();
			if (const FCustomSessionSetting* CodeSetting = Settings.CustomSettings.Find(JoinCodeKey))
			{
				Row.JoinCode = CodeSetting->Data.GetString();
			}
			Row.MaxPlayers = Settings.NumMaxConnections;
			// the host owns the session but is not one of its registered members
			Row.Players = FMath::Min<int32>(Settings.NumMaxConnections, Settings.NumMaxConnections - Session->GetNumOpenConnections() + 1);
			Self->FoundSessionIds.Add(Id);
			Self->FoundResults.Add(Row);
		}
		UE_LOG(LogWCOnline, Log, TEXT("FindSessions: %d found"), Self->FoundResults.Num());
		for (const FWCSessionResult& Row : Self->FoundResults)
		{
			UE_LOG(LogWCOnline, Log, TEXT("  [%d] code %s  %d / %d players"), Row.Index, *Row.JoinCode, Row.Players, Row.MaxPlayers);
		}
		Then(true, FString());
	});
}

void UWCOnlineSubsystem::FindSessions(const FString& JoinCode)
{
	TWeakObjectPtr<UWCOnlineSubsystem> WeakThis(this);
	RunFind(JoinCode, [WeakThis](bool bOk, const FString& Error)
	{
		if (UWCOnlineSubsystem* Self = WeakThis.Get())
		{
			Self->OnFindComplete.Broadcast(bOk, Self->FoundResults.Num(), Error);
		}
	});
}

void UWCOnlineSubsystem::JoinByCode(const FString& JoinCode)
{
	const FString Trimmed = JoinCode.TrimStartAndEnd();
	if (Trimmed.IsEmpty())
	{
		FinishJoin(false, TEXT("Enter a join code or the host's IP address"));
		return;
	}
	if (LooksLikeIpAddress(Trimmed))
	{
		// LAN join: travel straight to the host's IP (IP net driver), no EOS needed.
		APlayerController* PC = GetGameInstance()->GetFirstLocalPlayerController();
		if (!PC)
		{
			FinishJoin(false, TEXT("No local player controller to travel with"));
			return;
		}
		bLanSession = true;
		bInSession = true;
		CurrentJoinCode = Trimmed;
		UE_LOG(LogWCOnline, Log, TEXT("LAN join, travelling to %s"), *Trimmed);
		FinishJoin(true, FString());
		PC->ClientTravel(Trimmed, ETravelType::TRAVEL_Absolute);
		return;
	}
	TWeakObjectPtr<UWCOnlineSubsystem> WeakThis(this);
	RunFind(JoinCode, [WeakThis](bool bOk, const FString& Error)
	{
		UWCOnlineSubsystem* Self = WeakThis.Get();
		if (!Self)
		{
			return;
		}
		if (!bOk)
		{
			Self->FinishJoin(false, Error);
		}
		else if (Self->FoundSessionIds.Num() == 0)
		{
			Self->FinishJoin(false, TEXT("No game with that code"));
		}
		else
		{
			Self->JoinFoundSession(0);
		}
	});
}

void UWCOnlineSubsystem::JoinFoundSession(int32 Index)
{
	TSharedPtr<IOnlineServices> Services = EpicServices();
	if (LoginState != EWCLoginState::LoggedIn || !Services)
	{
		FinishJoin(false, TEXT("Not logged in"));
		return;
	}
	if (!FoundSessionIds.IsValidIndex(Index))
	{
		FinishJoin(false, TEXT("No such session (search again)"));
		return;
	}
	const FOnlineSessionId SessionId = FoundSessionIds[Index];
	const FString Code = FoundResults[Index].JoinCode;

	FJoinSession::Params Params;
	Params.LocalAccountId = LocalAccountId;
	Params.SessionName = SessionName;
	Params.SessionId = SessionId;
	Params.bPresenceEnabled = true;

	TWeakObjectPtr<UWCOnlineSubsystem> WeakThis(this);
	LeaveStaleThen(Services, LocalAccountId, [Services, Params = MoveTemp(Params), WeakThis, SessionId, Code]() mutable
	{
	Services->GetSessionsInterface()->JoinSession(MoveTemp(Params)).OnComplete([WeakThis, SessionId, Code](const TOnlineResult<FJoinSession>& Result)
	{
		UWCOnlineSubsystem* Self = WeakThis.Get();
		if (!Self)
		{
			return;
		}
		if (Result.IsError())
		{
			Self->FinishJoin(false, Result.GetErrorValue().GetLogString());
			return;
		}
		Self->bInSession = true;
		Self->CurrentJoinCode = Code;
		TSharedPtr<IOnlineServices> Svc = EpicServices();
		FGetResolvedConnectString::Params CParams;
		CParams.LocalAccountId = Self->LocalAccountId;
		CParams.SessionId = SessionId;
		TOnlineResult<FGetResolvedConnectString> Connect = Svc ? Svc->GetResolvedConnectString(MoveTemp(CParams))
		                                                       : TOnlineResult<FGetResolvedConnectString>(Errors::NotFound());
		if (Connect.IsError())
		{
			Self->FinishJoin(false, FString::Printf(TEXT("No host address: %s"), *Connect.GetErrorValue().GetLogString()));
			return;
		}
		const FString Url = Connect.GetOkValue().ResolvedConnectString;
		APlayerController* PC = Self->GetGameInstance()->GetFirstLocalPlayerController();
		if (!PC)
		{
			Self->FinishJoin(false, TEXT("No local player controller to travel with"));
			return;
		}
		UE_LOG(LogWCOnline, Log, TEXT("Joined session %s, travelling to %s"), *Code, *Url);
		Self->FinishJoin(true, FString());
		PC->ClientTravel(Url, ETravelType::TRAVEL_Absolute);
	});
	});
}

void UWCOnlineSubsystem::FinishJoin(bool bSuccess, const FString& Error)
{
	if (!bSuccess)
	{
		UE_LOG(LogWCOnline, Warning, TEXT("Join failed: %s"), *Error);
	}
	OnJoinComplete.Broadcast(bSuccess, Error);
}

void UWCOnlineSubsystem::LeaveSession()
{
	if (bLanSession)
	{
		bLanSession = false;
		bInSession = false;
		CurrentJoinCode.Empty();
		return;
	}
	TSharedPtr<IOnlineServices> Services = EpicServices();
	if (!bInSession || !Services)
	{
		return;
	}
	FLeaveSession::Params Params;
	Params.LocalAccountId = LocalAccountId;
	Params.SessionName = SessionName;
	Params.bDestroySession = true;    // only takes effect for the owner
	Services->GetSessionsInterface()->LeaveSession(MoveTemp(Params));
	bInSession = false;
	CurrentJoinCode.Empty();
}

// ====================================================================== console commands (testing without a menu)
// e.g.  UnrealEditor.exe WindowCleaning.uproject -game -log -ExecCmds="wc.Login"   then  wc.Host / wc.Find / wc.Join CODE
namespace
{
	UWCOnlineSubsystem* WCOnline(UWorld* World)
	{
		UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
		return GI ? GI->GetSubsystem<UWCOnlineSubsystem>() : nullptr;
	}

	FAutoConsoleCommandWithWorld CmdLogin(TEXT("wc.Login"), TEXT("EOS device-id login"),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World) { if (auto* S = WCOnline(World)) S->Login(); }));

	FAutoConsoleCommandWithWorld CmdHost(TEXT("wc.Host"), TEXT("Host an EOS session (prints the join code) and open the game map as listen server"),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World) { if (auto* S = WCOnline(World)) S->RunLoggedIn([S] { S->HostSession(); }); }));

	FAutoConsoleCommandWithWorldAndArgs CmdFind(TEXT("wc.Find"), TEXT("wc.Find [CODE] - list open EOS sessions"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (auto* S = WCOnline(World))
			{
				const FString Code = Args.Num() ? Args[0] : FString();
				S->RunLoggedIn([S, Code] { S->FindSessions(Code); });
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs CmdJoin(TEXT("wc.Join"), TEXT("wc.Join CODE - join a session by its join code"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (auto* S = WCOnline(World))
			{
				const FString Code = Args.Num() ? Args[0] : FString();
				S->RunLoggedIn([S, Code] { S->JoinByCode(Code); });
			}
		}));
}
