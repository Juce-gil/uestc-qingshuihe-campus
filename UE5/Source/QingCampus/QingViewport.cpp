#include "QingViewport.h"
#include "QingCrowd.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/FloatingPawnMovement.h"
#include "GameFramework/Pawn.h"
#include "Engine/World.h"
#include "Engine/Texture2D.h"
#include "Engine/Engine.h"
#include "ImageUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"
#include "Misc/Paths.h"

namespace
{
FString SavePath(){ return FPaths::ProjectSavedDir()/TEXT("Qingshuihe/Visitor.ini"); }
}

void UQingViewport::Setup()
{
    bStarted=true;
    bSaving=!FParse::Param(FCommandLine::Get(),TEXT("QingTest"));
    bDevHide=FParse::Param(FCommandLine::Get(),TEXT("NoCampusUI"));
    const FString Root=FPaths::ProjectContentDir()/TEXT("CampusData");
    TArray<FString> Lines;
    FFileHelper::LoadFileToStringArray(Lines,*(Root/TEXT("places.tsv")));
    TArray<FString> Keywords;
    FFileHelper::LoadFileToStringArray(Keywords,*(Root/TEXT("themes.tsv")));
    TSet<FString> NewList,WaterList;
    for(const FString& Entry:Keywords)
    {
        FString Code,Kind;
        if(Entry.Split(TEXT("\t"),&Code,&Kind))
        {
            if(Kind.Contains(TEXT("new")))NewList.Add(Code);
            if(Kind.Contains(TEXT("water")))WaterList.Add(Code);
        }
    }
    for(const auto& Row:Lines)
    {
        TArray<FString> Col;
        if(Row.ParseIntoArray(Col,TEXT("\t"),false)!=11)continue;
        FQingPlace& V=Places.AddDefaulted_GetRef();
        V.Code=Col[0];V.Title=Col[1];V.Key=Col[2];V.Group=Col[3];
        V.Position=FVector(FCString::Atod(*Col[4]),FCString::Atod(*Col[5]),FCString::Atod(*Col[6]));
        V.Angle=FRotator(FCString::Atod(*Col[7]),FCString::Atod(*Col[8]),0);
        V.Fov=FMath::Clamp(FCString::Atof(*Col[9]),30.f,110.f);
        V.bQuiet=Col[10]==TEXT("1");
        V.bNew=NewList.Contains(V.Code);
        V.bWater=WaterList.Contains(V.Code);
    }
    if(!Places.Num()) UE_LOG(LogTemp,Warning,TEXT("[Qing] No navigation data in %s"),*Root);
    if(bSaving)
    {
        TArray<FString> SavedStars;
        FFileHelper::LoadFileToStringArray(SavedStars,*(FPaths::ProjectSavedDir()/TEXT("Qingshuihe/Favorites.txt")));
        for(const auto& Code:SavedStars)if(PlaceIndex(Code)>=0)Stars.Add(Code);
    }
    FString Settings;
    if(bSaving && FFileHelper::LoadFileToString(Settings,*SavePath()))
    {
        TArray<FString> V;
        if(Settings.TrimStartAndEnd().ParseIntoArray(V,TEXT(" "),true)>=7 && V[0]==TEXT("14"))
        {
            Density=FMath::Clamp(FCString::Atoi(*V[1]),0,3);
            Gain=FMath::Clamp(FCString::Atoi(*V[2]),0,4);
            Invert=FMath::Clamp(FCString::Atoi(*V[3]),0,1);
            Hints=FMath::Clamp(FCString::Atoi(*V[4]),0,2);
            Quality=FMath::Clamp(FCString::Atoi(*V[5]),0,2);
            QueuePace=FMath::Clamp(FCString::Atoi(*V[6]),0,2);
            if(V.Num()>=8)Brightness=FMath::Clamp(FCString::Atoi(*V[7]),0,3);
        }
    }
    BaseGamma=GEngine?GEngine->GetDisplayGamma():2.2f;
    if(Brightness!=1)SetBrightness(Brightness);
    const TCHAR* Args=FCommandLine::Get();
    FString RequestedPlace;
    if(FParse::Value(Args,TEXT("QingPlace="),RequestedPlace))
    {
        PendingArrival=PlaceIndex(RequestedPlace);
        if(!Places.IsValidIndex(PendingArrival))
            UE_LOG(LogTemp,Warning,TEXT("[Qing] Unknown destination %s"),*RequestedPlace);
    }
    FString TestSpec;
    if(!bSaving && FParse::Value(Args,TEXT("QingTrial="),TestSpec))
    {
        TArray<FString> Items;
        TestSpec.ParseIntoArray(Items,TEXT("+"));
        for(const FString& Spec:Items)
        {
            FString Number,Action;
            if(Spec.Split(TEXT("."),&Number,&Action))Trials.Add(FCString::Atoi(*Number),Action);
        }
    }
    int32 Initial=0;
    const bool bSpecified=FParse::Value(Args,TEXT("QingQuality="),Initial);
    if(bSpecified)Quality=FMath::Clamp(Initial,0,2);
    else if(FParse::Value(Args,TEXT("sg.ShadowQuality "),Initial))Quality=FMath::Clamp(Initial-1,0,2);
    if(FParse::Value(Args,TEXT("QingCrowd="),Initial))Density=FMath::Clamp(Initial,0,3);
    if(FCString::Strifind(Args,TEXT("MaxSpeed 175")))QueuePace=0;
    if(!bSpecified && !FCString::Strifind(Args,TEXT("sg.ShadowQuality ")) && !Settings.IsEmpty())SetGraphics(Quality);
    UE_LOG(LogTemp,Display,TEXT("[Qing] Navigation available %d points, crowd %d"),Places.Num(),Density);
}

void UQingViewport::Store()const
{
    if(!bSaving)return;
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(SavePath()),true);
    const FString S=FString::Printf(TEXT("14 %d %d %d %d %d %d %d"),Density,Gain,Invert,Hints,Quality,Pace,Brightness);
    if(!FFileHelper::SaveStringToFile(S,*SavePath(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    {
        UE_LOG(LogTemp,Warning,TEXT("[Qing] Unable to write visitor preferences"));
    }
}

void UQingViewport::BindPawn(APawn* Pawn)
{
    BoundPawn=Pawn;WorldAge=0;TipAge=0;LastPlaceAt=0.;
    bWaiting=false;Notice.Empty();Nearest.Empty();
    FString Name=UGameplayStatics::GetCurrentLevelName(GetWorld(),true);
    Tone=Name.Contains(TEXT("Night"))?2:Name.Contains(TEXT("Dusk"))?1:0;
    bFlight=Pawn->GetClass()->GetName().Contains(TEXT("Tideborn"))||Pawn->GetClass()->GetName().Contains(TEXT("Glide"));
    if(auto* Move=Pawn->FindComponentByClass<UFloatingPawnMovement>())
    {
        Pace=Move->MaxSpeed<300.f?0:Move->MaxSpeed>1200.f?2:1;
    }
    if(QueuePace>=0)SetDrive(QueuePace);
    QueuePace=-1;
    if(bHaveAnchor){Locate(Anchor);bHaveAnchor=false;}
    if(Places.IsValidIndex(PendingArrival))
    {
        Locate(Places[PendingArrival]);
        PendingArrival=-1;
    }
    Position();
    UE_LOG(LogTemp,Display,TEXT("[Qing] Bound %s, %s, flight=%d, speed=%d"),*Pawn->GetClass()->GetName(),*Name,bFlight,Pace);
}

void UQingViewport::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    UWorld* W=GetWorld();
    if(!W || !W->IsGameWorld() || !W->HasBegunPlay())return;
    APlayerController* PC=W->GetFirstPlayerController();
    if(!PC || !PC->GetPawn() || !PC->IsLocalController())return;
    if(!bStarted)Setup();
    if(BoundPawn.Get()!=PC->GetPawn())BindPawn(PC->GetPawn());
    if(bWaiting)return;
    CheckCrowd();
    if(bPhotoShot && !FScreenshotRequest::IsScreenshotRequested())
    {
        bPhotoShot=false;
        const bool Saved=IFileManager::Get().FileSize(*CapturePath)>0;
        Announce(Saved?TEXT("照片已保存"):TEXT("照片保存失败"));
        UE_LOG(LogTemp,Display,TEXT("[Guide15] photo saved=%d"),int32(Saved));
    }
    if(!bSaving)Trial();
    if(bMapHeld)MapMotion(Pointer());
    UpdatePlanTiles();
    if(Page==EQingPage::Live)
    {
        const float Step=FMath::Min(DeltaTime,.1f);
        WorldAge+=Step;TipAge+=Step;
        if(WorldAge-LastPlaceAt>.37f)Position();
        if(auto* Move=BoundPawn->FindComponentByClass<UFloatingPawnMovement>())
        {
            Pace=Move->MaxSpeed<300.f?0:Move->MaxSpeed>1200.f?2:1;
        }
    }
    else
    {
        if(Page==EQingPage::Guide && Places.IsValidIndex(Index))
        {
            const TCHAR* Periods[]={TEXT("Day"),TEXT("Dusk"),TEXT("Night")};
            const FString NextCode=FString(Periods[Tone])/Places[Index].Code;
            if(NextCode!=CardCode)
            {
                CardCode=NextCode;
                const FString File=FPaths::ProjectContentDir()/TEXT("CampusData/Cards")/(NextCode+TEXT(".jpg"));
                Card=FImageUtils::ImportFileAsTexture2D(File);
                if(!bSaving)UE_LOG(LogTemp,Display,TEXT("[Qing] Preview %s %dx%d"),*CardCode,
                    Card?Card->GetSizeX():0,Card?Card->GetSizeY():0);
            }
        }
        const FVector2D Cur=Pointer();
        Hover=Hit(Cur);
        if(!bMapHeld && !Cur.Equals(LastPointer,.5) && Hover>=0)Focus=Hover;
        LastPointer=Cur;
    }
}

void UQingViewport::Position()
{
    LastPlaceAt=WorldAge;
    APawn* P=BoundPawn.Get();
    if(!P)return;
    const FVector Where=P->GetActorLocation();
    double D=1.e30;int32 Which=-1;
    for(int32 i=0;i<Places.Num();++i)
    {
        const double This=FVector::DistSquared(Where,Places[i].Position);
        if(This<D){D=This;Which=i;}
    }
    Nearest=D<9800.*9800. && Which>=0?Places[Which].Title:TEXT("清水河校区");
    if(Where.Z>11200)Nearest=TEXT("校园上空");
    if(Page==EQingPage::Live && Which>=0){Index=Which;}
}

void UQingViewport::Announce(const FString& Message)
{
    Notice=Message;TipAge=0;
}

int32 UQingViewport::PlaceIndex(const FString& Key)const
{
    return Places.IndexOfByPredicate([&](const FQingPlace& Item){return Item.Code.Equals(Key,ESearchCase::IgnoreCase);});
}

void UQingViewport::SetDrive(int32 NewSpeed)
{
    Pace=FMath::Clamp(NewSpeed,0,2);
    APawn* P=BoundPawn.Get();
    if(!P)return;
    if(auto* Move=P->FindComponentByClass<UFloatingPawnMovement>())
    {
        constexpr float S[][3]={{175,800,1650},{620,4000,6000},{3500,8700,9400}};
        Move->MaxSpeed=S[Pace][0];Move->Acceleration=S[Pace][1];Move->Deceleration=S[Pace][2];
        Move->Velocity=Move->Velocity.GetClampedToMaxSize(Move->MaxSpeed);
    }
}

void UQingViewport::SetBrightness(int32 Preset)
{
    Brightness=FMath::Clamp(Preset,0,3);
    if(!GEngine || GIsEditor)return;
    constexpr float Adjustments[]={-.21f,0.f,.24f,.49f};
    GEngine->DisplayGamma=Brightness==1?BaseGamma:FMath::Clamp(BaseGamma+Adjustments[Brightness],1.7f,3.f);
}

void UQingViewport::SetGraphics(int32 Preset)
{
    Quality=FMath::Clamp(Preset,0,2);
    if(!GEngine||!GetWorld())return;
    const int32 Q=Quality+1;
    const auto Apply=[this](const TCHAR* Cmd,int32 Value)
    {
        GEngine->Exec(GetWorld(),*FString::Printf(TEXT("%s %d"),Cmd,Value));
    };
    Apply(TEXT("sg.ShadowQuality"),Q);
    Apply(TEXT("sg.PostProcessQuality"),Q==1?1:3);
    Apply(TEXT("sg.EffectsQuality"),Q);
    Apply(TEXT("r.ScreenPercentage"),Q==1?80:100);
    Apply(TEXT("r.Shadow.CSM.MaxCascades"),Q==3?4:Q);
    Apply(TEXT("r.Shadow.MaxCSMResolution"),Q==1?1024:Q==2?1536:2048);
    Apply(TEXT("r.SSR.Quality"),Q==1?0:Q);
    Apply(TEXT("r.AmbientOcclusionLevels"),Q-1);
    GEngine->Exec(GetWorld(),Q==1?TEXT("r.Shadow.DistanceScale 0.49"):Q==2?TEXT("r.Shadow.DistanceScale 0.72"):TEXT("r.Shadow.DistanceScale 1.0"));
}

void UQingViewport::Locate(const FQingPlace& Target)
{
    APawn* P=BoundPawn.Get();
    if(!P)return;
    APlayerController* PC=GetWorld()->GetFirstPlayerController();
    if(!PC)return;
    if(auto* Move=P->GetMovementComponent())Move->StopMovementImmediately();
    PC->FlushPressedKeys();
    P->SetActorLocationAndRotation(Target.Position,Target.Angle,false,nullptr,ETeleportType::TeleportPhysics);
    PC->SetControlRotation(Target.Angle);
    PC->FOV(Target.Fov);
    if(Target.bQuiet)SetDrive(0);
    Position();
    Announce(Target.Title);
    UE_LOG(LogTemp,Display,TEXT("[Qing] Arrive %s, location=%s FOV %.2f"),*Target.Code,*P->GetActorLocation().ToString(),Target.Fov);
}

void UQingViewport::Travel(int32 When,bool Flight,int32 Destination)
{
    if(bWaiting || !BoundPawn.IsValid())return;
    When=FMath::Clamp(When,0,2);
    const bool HasTarget=Places.IsValidIndex(Destination);
    if(HasTarget)RecordView();
    SetPhoto(false);
    if(HasTarget && Places[Destination].bQuiet)Flight=false;
    if(When==Tone && Flight==bFlight)
    {
        PageTo(EQingPage::Live);
        if(HasTarget)Locate(Places[Destination]);
        return;
    }
    PendingArrival=Destination;
    bHaveAnchor=!HasTarget;
    QueuePace=Pace;
    if(bHaveAnchor)
    {
        const APlayerController* PC=GetWorld()->GetFirstPlayerController();
        Anchor.Position=BoundPawn->GetActorLocation();
        Anchor.Angle=PC->GetControlRotation();
        Anchor.Code=TEXT("anchor");
        Anchor.Title=Nearest;
        Anchor.Fov=(!Flight && !bFlight && PC->PlayerCameraManager)?PC->PlayerCameraManager->GetFOVAngle():90.f;
        Anchor.bQuiet=false;
        if(Flight && !bFlight && Anchor.Position.Z<300)Anchor.Position.Z+=180;
    }
    static const TCHAR* Scenes[]={TEXT("Day"),TEXT("Dusk"),TEXT("Night")};
    PageTo(EQingPage::Live);bWaiting=true;
    UGameplayStatics::OpenLevel(GetWorld(),FName(*(FString(TEXT("/Game/Qing/Maps/"))+Scenes[When])),true,
        Flight?TEXT("game=/Game/Qing/Flight/BP_GlideMode.BP_GlideMode_C"):TEXT(""));
}

void UQingViewport::PageTo(EQingPage Target)
{
    if(!GetWorld()||Page==Target)return;
    APlayerController* PC=GetWorld()->GetFirstPlayerController();
    if(!PC)return;
    bMapHeld=false;bDragged=false;
    if(Page==EQingPage::Live)
    {
        SetPhoto(false);
        Position();
        bPreviouslyPaused=UGameplayStatics::IsGamePaused(GetWorld());
        if(!bPreviouslyPaused)UGameplayStatics::SetGamePaused(GetWorld(),true);
        PC->FlushPressedKeys();
        FInputModeGameAndUI Inputs;
        Inputs.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
        Inputs.SetHideCursorDuringCapture(false);
        PC->SetInputMode(Inputs);PC->bShowMouseCursor=true;
        LastPointer=Pointer();
    }
    if(Target==EQingPage::Live)
    {
        PC->FlushPressedKeys();PC->bShowMouseCursor=false;
        PC->SetInputMode(FInputModeGameOnly());
        if(!bPreviouslyPaused)UGameplayStatics::SetGamePaused(GetWorld(),false);
        bQuickMap=false;
    }
    if(Target==EQingPage::Home)bQuickMap=false;
    if(Target==EQingPage::Guide && !Plan)Plan=FImageUtils::ImportFileAsTexture2D(FPaths::ProjectContentDir()/TEXT("CampusData/plan.png"));
    Page=Target;
    Focus=Page==EQingPage::Guide?QingCmd::Place+Index:
        Page==EQingPage::Prefs?QingCmd::Pace+Pace:Page==EQingPage::Keys?QingCmd::Back:
        Page==EQingPage::Exit?QingCmd::Leave:QingCmd::Resume;
    if(Page==EQingPage::Guide)
    {
        Zoom=0;SetCenter(FVector2D(.5,.5));BuildResults(0);
    }
    Hover=INDEX_NONE;Hits.Reset();Order.Reset();
    UE_LOG(LogTemp,Display,TEXT("[Qing] Page=%d paused=%d cursor=%d"),int32(Page),UGameplayStatics::IsGamePaused(GetWorld()),int32(PC->bShowMouseCursor));
}

void UQingViewport::CheckCrowd()
{
    if(Crowd.IsValid() && Crowd->GetWorld()==GetWorld()){Crowd->Amount(Density);return;}
    FActorSpawnParameters Params;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    Params.ObjectFlags|=RF_Transient;
    Crowd=GetWorld()->SpawnActor<AQingCrowd>(FVector::ZeroVector,FRotator::ZeroRotator,Params);
    if(Crowd.IsValid())Crowd->LoadScene(Density);
}
