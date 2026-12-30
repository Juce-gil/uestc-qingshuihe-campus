#pragma once

#include "CoreMinimal.h"
#include "Engine/GameViewportClient.h"
#include "QingViewport.generated.h"

class UCanvas;
class UTexture2D;
struct FCompositeFont;
class AQingCrowd;

struct FQingPlace
{
    FString Code;
    FString Title;
    FString Key;
    FString Group;
    FVector Position=FVector::ZeroVector;
    FRotator Angle=FRotator::ZeroRotator;
    float Fov=90.f;
    bool bQuiet=false;
    bool bNew=false;
    bool bWater=false;
};

struct FQingHit
{
    FVector2D A;
    FVector2D B;
    int32 Action=INDEX_NONE;
    bool Contains(const FVector2D& V) const {return V.X>=A.X && V.X<B.X && V.Y>=A.Y && V.Y<B.Y;}
};

enum class EQingPage : uint8 { Live, Home, Guide, Keys, Prefs, Exit };

namespace QingCmd
{
    constexpr int32 Resume=1, Guide=2, Controls=3, Prefs=4, Exit=5, Back=6, Quit=7, Leave=8, HideHints=9, Jump=10;
    constexpr int32 ShiftLeft=11, ShiftRight=12, Prev=13, Next=14, Reset=15, Detail=16;
    constexpr int32 Scene=20, Mode=30, Pace=40, Quality=50, Look=60, People=70, Hint=80, Reverse=90;
    constexpr int32 Light=100, Filter=120, Star=130, ZoomIn=131, ZoomOut=132, Recenter=133, Names=134;
    constexpr int32 ClosePin=135, Here=136, Chosen=137, Place=200, Spot=500, Pin=1000;
}

UCLASS(Transient)
class QINGCAMPUS_API UQingViewport : public UGameViewportClient
{
    GENERATED_BODY()
public:
    virtual void Tick(float DeltaTime) override;
    virtual bool InputKey(const FInputKeyEventArgs& Event) override;
    virtual bool InputAxis(FViewport* In, FInputDeviceId Device, FKey Key, float Delta, float DeltaTime, int32 Samples=1, bool bGamepad=false) override;
    virtual void PostRender(UCanvas* Canvas) override;
#if UE_ALLOW_EXEC_COMMANDS
    virtual bool Exec(UWorld* InWorld, const TCHAR* Cmd, FOutputDevice& Ar) override;
#endif
private:
    EQingPage Page=EQingPage::Live;
    UPROPERTY(Transient)
    TObjectPtr<UTexture2D> Plan;
    UPROPERTY(Transient)
    TObjectPtr<UTexture2D> Card;
    UPROPERTY(Transient)
    TMap<int32,TObjectPtr<UTexture2D>> TileMap;
    TArray<int32> TileKeys;
    bool bShowNames=true;
    void UpdatePlanTiles();
    TSharedPtr<FCompositeFont> Face;
    TSharedPtr<FCompositeFont> Latin;
    TWeakObjectPtr<APawn> BoundPawn;
    TWeakObjectPtr<AQingCrowd> Crowd;
    TArray<FQingPlace> Places;
    TArray<FQingHit> Hits;
    TArray<int32> Order;
    int32 Focus=1;
    int32 Hover=INDEX_NONE;
    int32 Index=0;
    int32 Offset=0;
    int32 Tone=0;
    int32 Pace=1;
    int32 Quality=1;
    int32 Gain=2;
    int32 Density=2;
    int32 Hints=1;
    int32 Invert=0;
    int32 Brightness=1;
    float BaseGamma=2.2f;
    int32 Requested=-1;
    int32 QueuePace=-1;
    int32 PendingArrival=-1;
    FQingPlace Anchor;
    bool bHaveAnchor=false;
    bool bFlight=false;
    bool bStarted=false;
    bool bCaptureLock=false;
    bool bWaiting=false;
    bool bQuickMap=false;
    bool bDevHide=false;
    bool bSaving=true;
    bool bPreviouslyPaused=false;
    float WorldAge=0.f;
    float TipAge=0.f;
    float MapScale=1.f;
    FVector2D Padding=FVector2D::ZeroVector;
    FVector2D LastPointer=FVector2D(-1,-1);
    FString Notice;
    FString Nearest;
    FString LastMessage;
    FString CardCode;
    double LastPlaceAt=0.;
    TSet<FKey> Held;
    int32 TrialFrame=0;
    TMultiMap<int32,FString> Trials;
    static constexpr int32 RowsPerPage=6;
    static constexpr int32 FilterCount=6;
    static constexpr int32 PlanGridSize=16;
    static constexpr int32 DetailZoom=3; // 8x and above use the full-resolution tiles.
    TArray<int32> Results;
    TSet<FString> Stars;
    TArray<TArray<int32>> Clusters;
    int32 Category=0;
    int32 ExpandedPin=INDEX_NONE;
    int32 Zoom=0;
    FVector2D MapCenter=FVector2D(.5,.5);
    FVector2D DragStart=FVector2D::ZeroVector;
    FVector2D DragOrigin=FVector2D::ZeroVector;
    bool bMapHeld=false;
    bool bDragged=false;
    bool bPhoto=false;
    bool bGrid=true;
    bool bPhotoShot=false;
    float PhotoFov=74.f;
    float PreviousFov=90.f;
    FString CapturePath;
    FQingPlace LastView;
    bool bLastFlight=false;
    bool bHasLast=false;
    void BuildResults(int32 Filter,bool Keep=true);
    void ToggleStar();
    bool InPlan(FVector2D Pt) const;
    FVector2D ToPlan(const FVector& WorldPt) const;
    FVector2D Chart(const FVector& WorldPt) const;
    void SetCenter(FVector2D Point);
    void ZoomChart(int32 By,FVector2D Around);
    void MapMotion(FVector2D Current);
    void FocusMap();
    void SetPhoto(bool Enabled);
    void ZoomPhoto(float By);
    void TakePhoto();
    void RecordView();
    void ReturnView();
    void Trial();
    void LogState() const;
    void Setup();
    void Store() const;
    void PageTo(EQingPage Target);
    void Announce(const FString& Message);
    void Position();
    void Pick(int32 Id);
    void Perform(int32 Action);
    void SetDrive(int32 NewSpeed);
    void SetGraphics(int32 Preset);
    void SetBrightness(int32 Preset);
    void Travel(int32 When,bool Flight, int32 Destination=-1);
    void Locate(const FQingPlace& Target);
    void BindPawn(APawn* Pawn);
    bool Navigate(FKey Key);
    int32 Hit(const FVector2D& At) const;
    FVector2D Pointer() const;
    void AdjustFocus(int32 Step);
    void AdjustLine(int32 Step);
    void CheckCrowd();
    int32 PlaceIndex(const FString& Key) const;
    void PushHit(float X,float Y,float W,float H,int32 Action,bool bKeyboard=true);
};
