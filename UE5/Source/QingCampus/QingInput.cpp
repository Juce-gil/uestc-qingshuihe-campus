#include "QingViewport.h"
#include "QingCrowd.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "Engine/World.h"
#include "Engine/Texture2D.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Framework/Application/SlateApplication.h"
#include "UnrealClient.h"
#include "InputKeyEventArgs.h"
#include "Misc/Paths.h"

FVector2D UQingViewport::Pointer()const
{
    if(!Viewport)return FVector2D(-1,-1);
    FIntPoint P;Viewport->GetMousePos(P);
    return (FVector2D(P)-Padding)/FMath::Max(MapScale,.05f);
}

void UQingViewport::PushHit(float X,float Y,float W,float H,int32 Action,bool bKeyboard)
{
    if(Action<0)return;
    Hits.Add({FVector2D(X,Y),FVector2D(X+W,Y+H),Action});
    if(bKeyboard)Order.AddUnique(Action);
}

int32 UQingViewport::Hit(const FVector2D& At)const
{
    for(int32 i=Hits.Num()-1;i>=0;--i)if(Hits[i].Contains(At))return Hits[i].Action;
    return INDEX_NONE;
}

void UQingViewport::Pick(int32 Id)
{
    if(!Places.IsValidIndex(Id))return;
    Index=Id;Offset=Index/7*7;
    Focus=QingCmd::Place+Index;
}

void UQingViewport::Perform(int32 A)
{
    namespace C=QingCmd;
    if(A<0 || bWaiting)return;
    if(A>=C::Pin){Pick(A-C::Pin);return;}
    if(A>=C::Place)
    {
        const int32 At=A-C::Place;
        if(At==Index && Places.IsValidIndex(At)){Travel(Tone,bFlight,At);return;}
        Pick(At);return;
    }
    switch(A)
    {
        case C::Resume: PageTo(EQingPage::Live);return;
        case C::Guide: PageTo(EQingPage::Guide);return;
        case C::Controls: PageTo(EQingPage::Keys);return;
        case C::Prefs: PageTo(EQingPage::Prefs);return;
        case C::Exit: PageTo(EQingPage::Exit);return;
        case C::Leave: PageTo(EQingPage::Home);return;
        case C::Back: PageTo(bQuickMap?EQingPage::Live:EQingPage::Home);return;
        case C::Quit:
            if(Page==EQingPage::Exit)
            {
                UE_LOG(LogTemp,Display,TEXT("[Qing] Exit confirmed"));
                UKismetSystemLibrary::QuitGame(GetWorld(),GetWorld()->GetFirstPlayerController(),EQuitPreference::Quit,false);
            }
            return;
        case C::Jump: if(Places.IsValidIndex(Index))Travel(Tone,bFlight,Index);return;
        case C::Next:
        case C::Prev:
            if(Places.Num()>0)
            {
                const int32 End=(Places.Num()-1)/7*7;
                const int32 NextStart=(A==C::Next?(Offset==End?0:Offset+7):(Offset==0?End:Offset-7));
                Pick(NextStart);
            }
            return;
        case C::Reset:
            Gain=2;Density=2;Hints=1;Invert=0;
            SetBrightness(1);SetGraphics(1);SetDrive(1);Focus=C::Pace+1;Store();return;
        default:break;
    }
    if(A>=C::Scene && A<C::Scene+3){Travel(A-C::Scene,bFlight);return;}
    if(A>=C::Mode && A<C::Mode+2){Travel(Tone,A==C::Mode+1);return;}
    if(A>=C::Pace && A<C::Pace+3)SetDrive(A-C::Pace);
    else if(A>=C::Quality && A<C::Quality+3)SetGraphics(A-C::Quality);
    else if(A>=C::Look && A<C::Look+5)Gain=A-C::Look;
    else if(A>=C::People && A<C::People+4)Density=A-C::People;
    else if(A>=C::Hint && A<C::Hint+3)Hints=A-C::Hint;
    else if(A>=C::Reverse && A<C::Reverse+2)Invert=A-C::Reverse;
    else if(A>=C::Light && A<C::Light+4)SetBrightness(A-C::Light);
    else return;
    Focus=A;
    Store();
}

void UQingViewport::AdjustFocus(int32 Step)
{
    if(Page==EQingPage::Guide && Places.Num())
    {
        Pick((Index+Step+Places.Num())%Places.Num());return;
    }
    if(Page==EQingPage::Prefs)
    {
        int32 Rows[]={QingCmd::Pace+Pace,QingCmd::Quality+Quality,QingCmd::Look+Gain,QingCmd::People+Density,
                      QingCmd::Hint+Hints,QingCmd::Reverse+Invert,QingCmd::Light+Brightness,QingCmd::Reset,QingCmd::Back};
        int32 i=0;
        for(int32 r=0;r<int32(UE_ARRAY_COUNT(Rows));++r)if((Rows[r]>=40 && Focus/10==Rows[r]/10)||Focus==Rows[r])i=r;
        Focus=Rows[(i+Step+int32(UE_ARRAY_COUNT(Rows)))%int32(UE_ARRAY_COUNT(Rows))];return;
    }
    if(!Order.Num())return;
    const int32 From=Order.IndexOfByKey(Focus);
    Focus=Order[(FMath::Max(0,From)+Step+Order.Num())%Order.Num()];
}

void UQingViewport::AdjustLine(int32 Step)
{
    if(Page==EQingPage::Guide){Perform(Step>0?QingCmd::Next:QingCmd::Prev);return;}
    if(Page==EQingPage::Prefs && Focus>=QingCmd::Pace && Focus<QingCmd::Place)
    {
        int32 Values[]={Pace,Quality,Gain,Density,Hints,Invert,Brightness};
        constexpr int32 Counts[]={3,3,5,4,3,2,4};
        const int32 At=(Focus-QingCmd::Pace)/10;
        if(At<0 || At>=int32(UE_ARRAY_COUNT(Counts)))return;
        Perform((At+4)*10+(Values[At]+Step+Counts[At])%Counts[At]);return;
    }
    AdjustFocus(Step);
}

bool UQingViewport::Navigate(FKey Key)
{
    if(!bStarted || bWaiting || !BoundPawn.IsValid())return false;
    const bool Shift=FSlateApplication::IsInitialized() && FSlateApplication::Get().GetModifierKeys().IsShiftDown();
    if(Key==EKeys::Escape || Key==EKeys::Gamepad_Special_Right)
    {
        if(Page==EQingPage::Live)PageTo(EQingPage::Home);
        else if(Page==EQingPage::Home || bQuickMap)PageTo(EQingPage::Live);
        else PageTo(EQingPage::Home);
        return true;
    }
    if(Key==EKeys::F10)
    {
        if(Page!=EQingPage::Exit){bQuickMap=false;PageTo(EQingPage::Exit);}
        return true;
    }
    if(!Shift && (Key==EKeys::M || Key==EKeys::H))
    {
        const auto NewPage=Key==EKeys::M?EQingPage::Guide:EQingPage::Keys;
        if(Page==EQingPage::Exit)return true;
        if(Page==EQingPage::Live)bQuickMap=true;
        if(Page==NewPage)Perform(QingCmd::Back);
        else PageTo(NewPage);
        return true;
    }
    if(Page==EQingPage::Live)
    {

        if(Shift)return false;
        if(Key==EKeys::Z || Key==EKeys::X || Key==EKeys::C ||
           Key==EKeys::End || Key==EKeys::PageUp || Key==EKeys::PageDown)
        {
            const int32 Value=Key==EKeys::Z || Key==EKeys::End?0:Key==EKeys::X || Key==EKeys::PageDown?1:2;
            SetDrive(Value);
            static const TCHAR* Msg[]={TEXT("慢行  1.75 m/s"),TEXT("巡游  6.2 m/s"),TEXT("加速  35 m/s")};
            Announce(Msg[Value]);return true;
        }
        if(Key==EKeys::F6 || Key==EKeys::F7 || Key==EKeys::F8 || Key==EKeys::V || Key==EKeys::B || Key==EKeys::N)
        {
            Travel(Key==EKeys::V || Key==EKeys::F6?0:Key==EKeys::B || Key==EKeys::F7?1:2,
                   Key==EKeys::V || Key==EKeys::B || Key==EKeys::N);
            return true;
        }
        if(Key==EKeys::Home){Travel(Tone,bFlight,PlaceIndex(TEXT("avenue")));return true;}
        if(Key==EKeys::F1 || Key==EKeys::F2 || Key==EKeys::F3 || Key==EKeys::F4 || Key==EKeys::F5)
        {
            const TCHAR* Code=Key==EKeys::F1?TEXT("commons"):Key==EKeys::F2?TEXT("workshop"):
                Key==EKeys::F3?TEXT("seminar"):Key==EKeys::F4?TEXT("dormitory"):TEXT("canteen");
            Travel(Tone,false,PlaceIndex(Code));return true;
        }
        return false;
    }
    if(Key==EKeys::F9)return false;
    if(Key==EKeys::Up || Key==EKeys::Gamepad_DPad_Up)AdjustFocus(-1);
    else if(Key==EKeys::Down || Key==EKeys::Tab || Key==EKeys::Gamepad_DPad_Down)AdjustFocus(Key==EKeys::Tab && Shift?-1:1);
    else if(Key==EKeys::Left || Key==EKeys::Gamepad_DPad_Left)AdjustLine(-1);
    else if(Key==EKeys::Right || Key==EKeys::Gamepad_DPad_Right)AdjustLine(1);
    else if(Key==EKeys::Enter || Key==EKeys::SpaceBar || Key==EKeys::Gamepad_FaceButton_Bottom)Perform(Page==EQingPage::Guide && Focus>=QingCmd::Place?QingCmd::Jump:Focus);
    else if(Key==EKeys::BackSpace || Key==EKeys::RightMouseButton || Key==EKeys::Gamepad_FaceButton_Right)Navigate(EKeys::Escape);
    else if(Key==EKeys::LeftMouseButton)Perform(Hit(Pointer()));
    else if(Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown)AdjustFocus(Key==EKeys::MouseScrollUp?-1:1);
    else if(Key==EKeys::PageUp || Key==EKeys::PageDown)AdjustLine(Key==EKeys::PageUp?-1:1);
    return true;
}

bool UQingViewport::InputKey(const FInputKeyEventArgs& Event)
{
    if(Event.Event==IE_Released && Held.Remove(Event.Key))return true;
    if(Event.Event==IE_Pressed || Event.Event==IE_DoubleClick)
    {
        if(Navigate(Event.Key))
        {
            if(Event.Key!=EKeys::MouseScrollUp && Event.Key!=EKeys::MouseScrollDown)Held.Add(Event.Key);
            return true;
        }
    }
    if(Event.Event==IE_Repeat && Held.Contains(Event.Key))
    {
        if(Page!=EQingPage::Live && (Event.Key==EKeys::Down||Event.Key==EKeys::Up))Navigate(Event.Key);
        return true;
    }
    if(Page!=EQingPage::Live && Event.Key!=EKeys::F9)return true;
    return Super::InputKey(Event);
}

bool UQingViewport::InputAxis(FViewport* In,FInputDeviceId Device,FKey Key,float Delta,float DeltaTime,int32 Samples,bool bGamepad)
{
    if(Page!=EQingPage::Live || bWaiting)return true;
    if(Key==EKeys::MouseX || Key==EKeys::MouseY)
    {
        constexpr float Coeff[]={.50f,.75f,1.f,1.35f,1.8f};
        Delta*=Coeff[Gain];
        if(Key==EKeys::MouseY && Invert)Delta=-Delta;
    }
    return Super::InputAxis(In,Device,Key,Delta,DeltaTime,Samples,bGamepad);
}

void UQingViewport::LogState()const
{
    if(Crowd.IsValid())Crowd->Report();
    const UWorld* W=GetWorld();
    const APlayerController* PC=W?W->GetFirstPlayerController():nullptr;
    UE_LOG(LogTemp,Display,TEXT("[QingTest] frame=%d page=%d pause=%d cursor=%d focus=%d pos=%s mode=%d scene=%d speed=%d quality=%d visitors=%d hints=%d look=%d invert=%d brightness=%d index=%d map=%d buttons=%d"),
        TrialFrame,int32(Page),W && UGameplayStatics::IsGamePaused(W),PC && PC->bShowMouseCursor,Focus,
        BoundPawn.IsValid()?*BoundPawn->GetActorLocation().ToString():TEXT("null"),bFlight,Tone,Pace,Quality,Density,Hints,Gain,Invert,Brightness,Index,Plan!=nullptr,Hits.Num());
}

void UQingViewport::Trial()
{
#if !UE_BUILD_SHIPPING
    ++TrialFrame;
    TArray<FString> Ops;Trials.MultiFind(TrialFrame,Ops,true);
    for(const FString& Op:Ops)
    {
        if(Op==TEXT("snap"))
        {
            const FString File=FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Campus_%04d.png"),TrialFrame);
            FScreenshotRequest::RequestScreenshot(File,true,false);
        }
        else if(Op==TEXT("state"))LogState();
        else if(Op.StartsWith(TEXT("click_")))
        {
            TArray<FString> V;Op.ParseIntoArray(V,TEXT("_"));
            if(V.Num()==3)Perform(Hit(FVector2D(FCString::Atof(*V[1]),FCString::Atof(*V[2]))));
        }
        else if(Op.StartsWith(TEXT("go_")))
        {
            const int32 At=PlaceIndex(Op.Mid(3));if(At>=0)Travel(Tone,bFlight,At);
        }
        else if(Op==TEXT("end"))UKismetSystemLibrary::QuitGame(GetWorld(),GetWorld()->GetFirstPlayerController(),EQuitPreference::Quit,false);
        else if(Op==TEXT("hud"))bDevHide=!bDevHide;
        else
        {
            FKey Key{FName(*Op)};
            if(Key.IsValid())
            {
                InputKey(FInputKeyEventArgs(Viewport,0,Key,IE_Pressed));
                InputKey(FInputKeyEventArgs(Viewport,0,Key,IE_Released));
            }
            else UE_LOG(LogTemp,Warning,TEXT("[QingTest] Unknown key %s"),*Op);
        }
    }
#endif
}

#if UE_ALLOW_EXEC_COMMANDS
bool UQingViewport::Exec(UWorld* InWorld,const TCHAR* Cmd,FOutputDevice& Ar)
{
    if(FParse::Command(&Cmd,TEXT("QingUI")))
    {
        if(FParse::Command(&Cmd,TEXT("Esc")))Navigate(EKeys::Escape);
        else if(FParse::Command(&Cmd,TEXT("Map")))Navigate(EKeys::M);
        else if(FParse::Command(&Cmd,TEXT("Help")))Navigate(EKeys::H);
        else LogState();
        return true;
    }
    return Super::Exec(InWorld,Cmd,Ar);
}
#endif
