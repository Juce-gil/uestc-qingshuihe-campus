#include "QingViewport.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"

namespace
{
constexpr double ChartSide=462., ChartLeft=491., ChartTop=141.;
constexpr double CenterX=ChartLeft+ChartSide*.5, CenterY=ChartTop+ChartSide*.5;
constexpr int32 MaxZoom=5;
}

void UQingViewport::BuildResults(int32 Filter,bool Keep)
{
    Category=FMath::Clamp(Filter,0,FilterCount-1);
    Results.Reset();
    Clusters.Reset();ExpandedPin=INDEX_NONE;
    for(int32 i=0;i<Places.Num();++i)
    {
        const auto& P=Places[i];
        if((Category==1 && !P.bNew) || (Category==2 && P.Group!=TEXT("室内"))
            || (Category==3 && !P.bWater) || (Category==5 && !Stars.Contains(P.Code)))continue;
        Results.Add(i);
    }
    if(Category==4 && BoundPawn.IsValid())
    {
        const FVector Here=BoundPawn->GetActorLocation();
        Results.StableSort([&](int32 A,int32 B){
            return FVector::DistSquared(Here,Places[A].Position)<FVector::DistSquared(Here,Places[B].Position);
        });
    }
    if(Results.IsEmpty())
    {
        Index=INDEX_NONE;Offset=0;Focus=QingCmd::Filter+Category;CardCode.Reset();Card=nullptr;
    }
    else
    {
        const int32 NewIndex=Keep && Results.Contains(Index)?Index:Results[0];
        Pick(NewIndex);
    }
    if(!bSaving)UE_LOG(LogTemp,Display,TEXT("[Guide15] filter=%d count=%d index=%d favorites=%d"),Category,Results.Num(),Index,Stars.Num());
}

void UQingViewport::ToggleStar()
{
    if(!Places.IsValidIndex(Index))return;
    const FString Code=Places[Index].Code;
    if(Stars.Contains(Code))Stars.Remove(Code);else Stars.Add(Code);
    if(bSaving)
    {
        TArray<FString> Saved;
        for(const auto& P:Places)if(Stars.Contains(P.Code))Saved.Add(P.Code);
        const FString File=FPaths::ProjectSavedDir()/TEXT("Qingshuihe/Favorites.txt");
        IFileManager::Get().MakeDirectory(*FPaths::GetPath(File),true);
        if(!FFileHelper::SaveStringToFile(FString::Join(Saved,TEXT("\n")),*File,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {
            UE_LOG(LogTemp,Warning,TEXT("[Guide15] Could not save favorites"));
        }
    }
    BuildResults(Category,true);
}

bool UQingViewport::InPlan(FVector2D Pt)const
{
    return FMath::Abs(Pt.X-CenterX)<ChartSide/2 && FMath::Abs(Pt.Y-CenterY)<ChartSide/2;
}

FVector2D UQingViewport::Chart(const FVector& WorldPt)const
{
    return FVector2D((WorldPt.X*.01+1045.)/2150.,(WorldPt.Y*.01+1095.)/2150.);
}

FVector2D UQingViewport::ToPlan(const FVector& WorldPt)const
{
    return FVector2D(CenterX,CenterY)+(Chart(WorldPt)-MapCenter)*(ChartSide*(1<<Zoom));
}

void UQingViewport::SetCenter(FVector2D Point)
{
    const double Edge=.5/(1<<Zoom);
    MapCenter=FVector2D(FMath::Clamp(Point.X,Edge,1.-Edge),FMath::Clamp(Point.Y,Edge,1.-Edge));
}

void UQingViewport::FocusMap()
{
    if(!Places.IsValidIndex(Index))return;
    const FVector P=Places[Index].Position;
    const auto Pt=ToPlan(P);
    if(FMath::Abs(Pt.X-CenterX)>ChartSide*.41 || FMath::Abs(Pt.Y-CenterY)>ChartSide*.41)SetCenter(Chart(P));
}

void UQingViewport::ZoomChart(int32 By,FVector2D Around)
{
    ExpandedPin=INDEX_NONE;
    const int32 Old=Zoom;
    Zoom=FMath::Clamp(Zoom+By,0,MaxZoom);
    if(Old==Zoom)return;
    const FVector2D Delta=(Around-FVector2D(CenterX,CenterY))/ChartSide;
    SetCenter(MapCenter+Delta*(1./(1<<Old)-1./(1<<Zoom)));
    if(!bSaving)UE_LOG(LogTemp,Display,TEXT("[Guide15] zoom=%d center=%.4f,%.4f"),1<<Zoom,MapCenter.X,MapCenter.Y);
}

void UQingViewport::MapMotion(FVector2D Current)
{
    if(!bMapHeld || !Viewport)return;
    const FVector2D Shift=DragStart-Current;
    if(Zoom && (bDragged || Shift.SizeSquared()>16.))
    {
        ExpandedPin=INDEX_NONE;bDragged=true;SetCenter(DragOrigin+Shift/(ChartSide*(1<<Zoom)));
    }
}

void UQingViewport::SetPhoto(bool Enabled)
{
    if(bPhoto==Enabled || !GetWorld())return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    if(!PC)return;
    if(Enabled)
    {
        PreviousFov=PC->PlayerCameraManager?PC->PlayerCameraManager->GetFOVAngle():90.f;
        PhotoFov=FMath::Clamp(PreviousFov,20.f,110.f);
        Notice.Reset();
    }
    bPhoto=Enabled;
    PC->FOV(bPhoto?PhotoFov:PreviousFov);
}

void UQingViewport::ZoomPhoto(float By)
{
    if(!bPhoto || !GetWorld())return;
    PhotoFov=FMath::Clamp(PhotoFov+By,20.f,110.f);
    if(auto* PC=GetWorld()->GetFirstPlayerController())PC->FOV(PhotoFov);
}

void UQingViewport::TakePhoto()
{
    if(FScreenshotRequest::IsScreenshotRequested() || bPhotoShot)return;
    const FString Dir=FPaths::ProjectSavedDir()/TEXT("Screenshots/Windows");
    IFileManager::Get().MakeDirectory(*Dir,true);
    CapturePath=Dir/(TEXT("Qingshuihe_")+FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S_%s"))+TEXT(".png"));
    bPhotoShot=true;
    FScreenshotRequest::RequestScreenshot(CapturePath,false,false);
}

void UQingViewport::RecordView()
{
    if(!BoundPawn.IsValid() || !GetWorld())return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    if(!PC)return;
    LastView.Position=BoundPawn->GetActorLocation();
    LastView.Angle=PC->GetControlRotation();
    LastView.Fov=bPhoto?PreviousFov:PC->PlayerCameraManager?PC->PlayerCameraManager->GetFOVAngle():90.f;
    LastView.Code=TEXT("return");
    LastView.Title=TEXT("已返回上个视点");
    bLastFlight=bFlight;bHasLast=true;
}

void UQingViewport::ReturnView()
{
    if(!bHasLast){Announce(TEXT("还没有上一处视点"));return;}
    const FQingPlace Prior=LastView;
    const bool Fly=bLastFlight;
    RecordView();
    SetPhoto(false);
    if(Fly==bFlight){Locate(Prior);return;}
    Travel(Tone,Fly);
    Anchor=Prior;
}




// Load one visible tile per frame, prioritising the centre. The overview
// stays behind the tiles while loading or if a file is unavailable.
void UQingViewport::UpdatePlanTiles()
{
    if(Page!=EQingPage::Guide || Zoom<DetailZoom)
    {
        if(TileMap.Num())
        {
            TileMap.Reset();
            TileKeys.Reset();
        }
        return;
    }
    const double Half=0.5*PlanGridSize/(1<<Zoom);
    const FVector2D Center=MapCenter*PlanGridSize;
    const int32 MinX=FMath::Max(0,FMath::FloorToInt(Center.X-Half));
    const int32 MinY=FMath::Max(0,FMath::FloorToInt(Center.Y-Half));
    const int32 EndX=FMath::Min(PlanGridSize,FMath::CeilToInt(Center.X+Half));
    const int32 EndY=FMath::Min(PlanGridSize,FMath::CeilToInt(Center.Y+Half));
    TArray<int32,TInlineAllocator<9>> Wanted;
    for(int32 Y=MinY;Y<EndY;++Y)
    {
        for(int32 X=MinX;X<EndX;++X)Wanted.Add(Y*PlanGridSize+X);
    }
    const auto DistanceSquared=[&](int32 Id)
    {
        const FVector2D TileCenter(Id%PlanGridSize+0.5,Id/PlanGridSize+0.5);
        return (TileCenter-Center).SizeSquared();
    };
    Wanted.Sort([&](int32 A,int32 B){return DistanceSquared(A)<DistanceSquared(B);});
    bool bLoaded=false;
    for(int32 Id:Wanted)
    {
        if(!TileMap.Contains(Id))
        {
            if(bLoaded)continue;
            const FString Path=FPaths::ProjectContentDir()/TEXT("CampusData/PlanTiles")/FString::Printf(TEXT("%03d.png"),Id);
            UTexture2D* Image=FImageUtils::ImportFileAsTexture2D(Path);
            if(Image)
            {
                // Bilinear filtering must never blend in the opposite edge of this tile.
                Image->AddressX=TA_Clamp;
                Image->AddressY=TA_Clamp;
                Image->RefreshSamplerStates();
                if(!bSaving)UE_LOG(LogTemp,Display,TEXT("[Atlas] Ready %03d %dx%d"),Id,Image->GetSizeX(),Image->GetSizeY());
            }
            else
            {
                UE_LOG(LogTemp,Warning,TEXT("[Atlas] Missing tile %d"),Id);
            }
            TileMap.Add(Id,Image);
            bLoaded=true;
        }
        TileKeys.Remove(Id);TileKeys.Add(Id);
    }
    while(TileKeys.Num()>12)
    {
        TileMap.Remove(TileKeys[0]);TileKeys.RemoveAt(0);
    }
}

