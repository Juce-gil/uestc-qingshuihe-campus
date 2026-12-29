#include "QingCrowd.h"
#include "Engine/World.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/PlayerController.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Algo/BinarySearch.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

FVector FCampusLoop::At(float D)const
{
    const float Run=Arc.Last();
    D=FMath::Fmod(D,Run);
    if(D<0)D+=Run;
    const int32 B=FMath::Clamp(Algo::UpperBound(Arc,D),1,Arc.Num()-1);
    return FMath::Lerp(Points[B-1],Points[B],(D-Arc[B-1])/FMath::Max(.01f,Arc[B]-Arc[B-1]));
}

AQingCrowd::AQingCrowd()
{
    PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.bStartWithTickEnabled=true;
    PrimaryActorTick.TickGroup=TG_PrePhysics;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Outdoor")));
    RootComponent->SetMobility(EComponentMobility::Movable);
    SetCanBeDamaged(false);
    SetActorEnableCollision(false);
    SetReplicates(false);
}

void AQingCrowd::LoadScene(int32 Level)
{
    const FString Dir=FPaths::ProjectContentDir()/TEXT("CampusData");
    TArray<FString> Lines;
    FFileHelper::LoadFileToStringArray(Lines,*(Dir/TEXT("paths.tsv")));
    for(const FString& S:Lines)
    {
        TArray<FString> Pts;
        if(S.ParseIntoArray(Pts,TEXT("\t"),true)<4)continue;
        FCampusLoop& Path=Loops.AddDefaulted_GetRef();
        Path.Points.Reserve(Pts.Num());Path.Arc.Reserve(Pts.Num());
        for(int32 n=1;n<Pts.Num();++n)
        {
            TArray<FString> xyz;
            if(Pts[n].ParseIntoArray(xyz,TEXT(","),true)!=3)continue;
            FVector P(FCString::Atod(*xyz[0]),FCString::Atod(*xyz[1]),FCString::Atod(*xyz[2]));
            if(Path.Points.Num() && FVector::DistSquared(Path.Points.Last(),P)<.01)continue;
            const float Along=Path.Arc.IsEmpty()?0.f:Path.Arc.Last()+float(FVector::Distance(P,Path.Points.Last()));
            Path.Arc.Add(Along);Path.Points.Add(P);
        }
        if(Path.Points.Num()>1)
        {
            Path.Arc.Add(Path.Arc.Last()+float(FVector::Distance(Path.Points[0],Path.Points.Last())));
            Path.Points.Add(FVector(Path.Points[0]));
        }
    }
    Lines.Reset();FFileHelper::LoadFileToStringArray(Lines,*(Dir/TEXT("visitors.tsv")));
    for(const FString& S:Lines)
    {
        TArray<FString> A;
        if(S.ParseIntoArray(A,TEXT("\t"),false)!=12)continue;
        FCampusPerson P;
        P.Tier=FCString::Atoi(*A[0]);P.Mesh=FCString::Atoi(*A[1]);P.Loop=FCString::Atoi(*A[2]);
        P.Start=FCString::Atof(*A[3]);P.Phase=FCString::Atof(*A[4]);
        P.Speed=FCString::Atof(*A[5]);P.Scale=FCString::Atof(*A[6]);P.Rate=FCString::Atof(*A[7]);
        P.Location=FVector(FCString::Atod(*A[8]),FCString::Atod(*A[9]),FCString::Atod(*A[10]));
        P.Yaw=FCString::Atof(*A[11]);
        if(P.Loop< -3 || P.Mesh<0 || P.Mesh>=8 || P.Tier<1 || P.Tier>3 || P.Scale<.5f || P.Scale>1.5f)continue;
        if(P.Loop>=0 && (!Loops.IsValidIndex(P.Loop) || Loops[P.Loop].Points.Num()<4 || Loops[P.Loop].Arc.Last()<100.f))continue;
        People.Add(P);
    }
    for(int32 k=1;k<=8;++k)
    {
        const FString Name=FString::Printf(TEXT("/Game/Qing/Walkers/SK_Walker%02d.SK_Walker%02d"),k,k);
        Styles.Add(LoadObject<USkeletalMesh>(nullptr,*Name));
    }
    Walk=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Qing/Walkers/AS_Walk.AS_Walk"));
    Wait=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Qing/Walkers/AS_Idle.AS_Idle"));
    ReadClip=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Qing/Walkers/AS_Read.AS_Read"));
    MealClip=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Qing/Walkers/AS_Meal.AS_Meal"));
    for(int32 k=1;k<=8;++k)
    {
        const FString Name=FString::Printf(TEXT("/Game/Qing/Walkers/SK_Seated%02d.SK_Seated%02d"),k,k);
        Styles.Add(LoadObject<USkeletalMesh>(nullptr,*Name));
    }
    for(int32 k=1;k<=8;++k)
    {
        const FString Name=FString::Printf(TEXT("/Game/Qing/Walkers/SK_Diner%02d.SK_Diner%02d"),k,k);
        Styles.Add(LoadObject<USkeletalMesh>(nullptr,*Name));
    }
    bReady=Walk && Wait && ReadClip && MealClip && People.Num()>0 && !Styles.Contains(nullptr);
    Bodies.SetNum(People.Num());
    UE_LOG(LogTemp,Display,TEXT("[QingCrowd] ready=%d routes=%d people=%d walk=%.3f idle=%.3f"),bReady,Loops.Num(),People.Num(),Walk?Walk->GetPlayLength():0.f,Wait?Wait->GetPlayLength():0.f);
    if(!bReady){SetActorTickEnabled(false);return;}
    Amount(Level);
}

void AQingCrowd::Amount(int32 Level)
{
    if(!bReady || Level==Current)return;
    Current=Level;
    int32 Total=0;
    for(int32 i=0;i<People.Num();++i)
    {
        if(People[i].Tier>Current)Hide(i);else ++Total;
    }
    UE_LOG(LogTemp,Display,TEXT("[QingCrowd] density=%d active=%d"),Current,Total);
    SetActorTickEnabled(Current>0);
    if(Current>0)Update();
}

void AQingCrowd::Hide(int32 ID)
{
    if(!People[ID].bSeen)return;
    if(auto* C=Bodies[ID].Get())
    {
        C->SetVisibility(false);C->SetComponentTickEnabled(false);
    }
    People[ID].bSeen=false;
}

void AQingCrowd::Show(int32 ID)
{
    FCampusPerson& P=People[ID];
    const bool bWalking=P.Loop>=0;
    USkeletalMeshComponent* C=Bodies[ID];
    const FRotator R(0,P.Yaw,0);
    if(!C)
    {
        C=NewObject<USkeletalMeshComponent>(this,NAME_None,RF_Transient);
        Bodies[ID]=C;
        C->SetMobility(EComponentMobility::Movable);
        C->SetupAttachment(GetRootComponent());
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetGenerateOverlapEvents(false);
        C->SetCanEverAffectNavigation(false);
        C->SetSkeletalMesh(Styles[P.Mesh+(P.Loop==-2?8:P.Loop==-3?16:0)]);
        C->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        C->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
        C->SetCastShadow(true);C->SetBoundsScale(1.25f);
        C->SetRelativeTransform(FTransform(R,P.Location,FVector(P.Scale)));
        C->RegisterComponent();
        C->AddTickPrerequisiteActor(this);
    }
    if(!P.bSeen)
    {
        C->SetVisibility(true);C->SetComponentTickEnabled(true);
        UAnimSequence* Sequence=bWalking?Walk.Get():P.Loop==-2?ReadClip.Get():P.Loop==-3?MealClip.Get():Wait.Get();
        C->PlayAnimation(Sequence,true);
        C->SetPlayRate(P.Rate);
        C->SetPosition(FMath::Fmod(P.Phase*Sequence->GetPlayLength()+Clock*P.Rate,Sequence->GetPlayLength()),false);
    }
    if(!P.bSeen || bWalking)
        C->SetWorldLocationAndRotation(P.Location,R,false,nullptr,ETeleportType::None);
    P.bSeen=true;
}

void AQingCrowd::Update()
{
    const APlayerController* PC=GetWorld()->GetFirstPlayerController();
    if(!PC)return;
    FVector Eye;FRotator Camera;
    PC->GetPlayerViewPoint(Eye,Camera);
    for(int32 i=0;i<People.Num();++i)
    {
        auto& P=People[i];
        if(P.Tier>Current)continue;
        float Arc=0.f;
        if(P.Loop>=0)
        {
            Arc=P.Start+Clock*P.Speed;
            P.Location=Loops[P.Loop].At(Arc);
        }
        const double D2=FVector::DistSquared(Eye,P.Location);
        if(D2>FMath::Square(P.Loop< -1?(P.bSeen?6600.:5800.):(P.bSeen?18000.:16400.)))
        {
            Hide(i);continue;
        }
        if(P.Loop>=0)
        {
            const auto& L=Loops[P.Loop];
            const auto Dir=L.At(Arc+31.f)-L.At(Arc-18.f);
            P.Yaw=float(Dir.Rotation().Yaw);
        }
        Show(i);
    }
}

void AQingCrowd::Tick(float DT)
{
    Super::Tick(DT);
    if(!bReady || !Current)return;
    Clock+=DT;
    Update();
}

void AQingCrowd::Report()const
{
    int32 Visible=0,Moving=0,Idle=0,Seated=0,First=-1;
    for(int32 i=0;i<People.Num();++i)
    {
        if(People[i].bSeen && Bodies[i])
        {
            ++Visible;
            if(People[i].Loop>=0){++Moving;if(First<0&&Bodies[i]->WasRecentlyRendered(.2f))First=i;}
            else if(People[i].Loop< -1)++Seated;else ++Idle;
        }
    }
    UE_LOG(LogTemp,Display,TEXT("[QingCrowd] time=%.3f visible=%d walking=%d waiting=%d seated=%d"),Clock,Visible,Moving,Idle,Seated);
    if(First>=0)
    {
        const auto* C=Bodies[First].Get();
        const auto Head=C->GetSocketLocation(TEXT("Head"));
        const auto Foot=C->GetSocketLocation(TEXT("FootL"));
        const auto Toes=C->GetSocketLocation(TEXT("ToeL"));
        const auto Facing=C->GetForwardVector();
        const auto* Seq=C->GetSingleNodeInstance();
        UE_LOG(LogTemp,Display,TEXT("[QingCrowd] visitor=%d mesh=%d pos=%s head=%.1f foot=%.1f toe=%.1f forward=%.2f length=%.2f clip=%.3f"),
            First,People[First].Mesh,*C->GetComponentLocation().ToString(),Head.Z-People[First].Location.Z,Foot.Z-People[First].Location.Z,Toes.Z-People[First].Location.Z,
            FVector::DotProduct(Toes-Foot,Facing),(Toes-Foot).Length(),Seq?Seq->GetCurrentTime():-1.f);
    }
}
