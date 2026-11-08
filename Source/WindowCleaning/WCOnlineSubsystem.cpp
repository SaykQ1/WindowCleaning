#include "WCOnlineSubsystem.h"

#include "Online/OnlineServices.h"
#include "Online/Auth.h"
#include "Online/OnlineServicesEpicCommon.h"
#include "IEOSSDKManager.h"
#include "eos_sdk.h"
#include "eos_connect.h"

DEFINE_LOG_CATEGORY_STATIC(LogWCOnline, Log, All);

using namespace UE::Online;

namespace
{
	TSharedPtr<IOnlineServices> EpicServices()
	{
		return GetServices(EOnlineServices::Epic);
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

void UWCOnlineSubsystem::Login()
{
	if (LoginState == EWCLoginState::LoggingIn || LoginState == EWCLoginState::LoggedIn)
	{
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
		FinishLogin(false, TEXT("Epic online services not available (plugin / [OnlineServices] config)"));
		return;
	}
	TSharedPtr<FOnlineServicesEpicCommon> Epic = StaticCastSharedPtr<FOnlineServicesEpicCommon>(Services);
	IEOSPlatformHandlePtr Platform = Epic->GetEOSPlatformHandle();
	if (!Platform)
	{
		FinishLogin(false, TEXT("No EOS platform (check [EOSSDK.Platform.WindowCleaning] ids and ClientId / ClientSecret)"));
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
			Self->LocalUserId = ToLogString(Result.GetOkValue().AccountInfo->AccountId);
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
}
