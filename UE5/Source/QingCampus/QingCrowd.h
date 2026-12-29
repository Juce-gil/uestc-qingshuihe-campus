#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "QingCrowd.generated.h"

class USkeletalMesh;
class USkeletalMeshComponent;
class UAnimSequence;

struct FCampusLoop
{
    TArray<FVector> Points;
    TArray<float> Arc;
    FVector At(float D)const;
};

struct FCampusPerson
{
    int32 Tier=2;
    int32 Mesh=0;
    int32 Loop=-1;
    float Start=0;
    float Phase=0;
    float Speed=115.f;
    float Scale=1;
    float Rate=1;
    FVector Location=FVector::ZeroVector;
    float Yaw=0;
    bool bSeen=false;
};

UCLASS(Transient, NotPlaceable)
class QINGCAMPUS_API AQingCrowd : public AActor
{
    GENERATED_BODY()
public:
    AQingCrowd();
    void LoadScene(int32 Level);
    void Amount(int32 Level);
    void Report()const;
    virtual void Tick(float DT)override;
private:
    UPROPERTY(Transient)
    TArray<TObjectPtr<USkeletalMesh>> Styles;
    UPROPERTY(Transient)
    TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;
    UPROPERTY(Transient)
    TObjectPtr<UAnimSequence> Walk;
    UPROPERTY(Transient)
    TObjectPtr<UAnimSequence> Wait;
    UPROPERTY(Transient)
    TObjectPtr<UAnimSequence> ReadClip;
    UPROPERTY(Transient)
    TObjectPtr<UAnimSequence> MealClip;
    TArray<FCampusLoop> Loops;
    TArray<FCampusPerson> People;
    int32 Current=-1;
    float Clock=0;
    bool bReady=false;
    void Update();
    void Show(int32 ID);
    void Hide(int32 ID);
};
