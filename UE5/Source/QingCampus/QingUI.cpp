#include "QingViewport.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "CanvasItem.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/SlateFontInfo.h"
#include "Misc/Paths.h"

namespace
{
FLinearColor Tint(uint32 V,float Alpha=1.f)
{
    FLinearColor C=FLinearColor::FromSRGBColor(FColor(uint8(V>>16),uint8(V>>8),uint8(V),255));
    C.A=Alpha;return C;
}
const FLinearColor Ink=Tint(0x0b2226), Paper=Tint(0xfff9e9), Olive=Tint(0x263e3c), Muted=Tint(0xabbdba);
const FLinearColor Gold=Tint(0xf6cc80), Sage=Tint(0x83dac4), Rule=Tint(0x345252), Warn=Tint(0xffab8c);
const FLinearColor Tile=Tint(0x183337), Soft=Tint(0x254946), Night=Tint(0x0c2226,.974f);
const TCHAR* const Tones[]={TEXT("白昼"),TEXT("黄昏"),TEXT("夜晚")};
const TCHAR* const Modes[]={TEXT("自由视角"),TEXT("角色飞行")};
const TCHAR* const Speeds[]={TEXT("慢行"),TEXT("巡游"),TEXT("加速")};

struct FVisitPaint
{
    UCanvas* Canvas;
    TSharedPtr<FCompositeFont> Face;
    TSharedPtr<FCompositeFont> Bold;
    FVector2D Origin;
    float Scale;
    float Alpha=1.f;
    FVector2D Pt(float X,float Y)const{return Origin+FVector2D(X,Y)*Scale;}
    void Box(float X,float Y,float W,float H,FLinearColor C)const
    {
        if(W<=0||H<=0)return;
        C.A*=Alpha;
        FCanvasTileItem Item(Pt(X,Y),FVector2D(W,H)*Scale,C);
        Item.BlendMode=SE_BLEND_Translucent;Canvas->DrawItem(Item);
    }
    void Round(float X,float Y,float W,float H,FLinearColor C,float R=8.f)const
    {
        R=FMath::Min(R,H*.5f);
        const float Step=1.f/Scale;
        const int N=FMath::Max(1,FMath::RoundToInt(R*Scale));
        R=N*Step;
        Box(X,Y+R,W,H-2*R,C);
        for(int i=0;i<N;++i)
        {
            const float Dy=R-(i+.5f)*Step;
            const float Edge=R-FMath::Sqrt(FMath::Max(0.f,R*R-Dy*Dy));
            Box(X+Edge,Y+i*Step,W-2*Edge,Step,C);
            Box(X+Edge,Y+H-(i+1)*Step,W-2*Edge,Step,C);
        }
    }
    void Dot(float X,float Y,float R,FLinearColor C)const{Round(X-R,Y-R,2*R,2*R,C,R);}
    void Line(float X,float Y,float X2,float Y2,FLinearColor C,float Th=1.5f)const
    {
        C.A*=Alpha;Canvas->K2_DrawLine(Pt(X,Y),Pt(X2,Y2),FMath::Max(1.f,Th*Scale),C);
    }
    void Text(const FString& S,float X,float Y,float Size,FLinearColor C,bool Center=false,bool Strong=false)const
    {
        C.A*=Alpha;
        FSlateFontInfo Info(Strong?Bold:Face,FMath::Max(6.f,FMath::RoundToFloat(Size*.75f*Scale)));
        FCanvasTextItem Item(Pt(X,Y),FText::FromString(S),Info,C);
        // UE 5.5 checks the UFont cache first, even with a complete composite font descriptor.
        Item.Font=GEngine->GetMediumFont();
        Item.bCentreY=true;Item.bCentreX=Center;
        Canvas->DrawItem(Item);
    }
    void Key(const FString& S,float X,float Y,float W=36,float H=27)const
    {
        Round(X,Y-H/2,W,H,Tint(0x324e4c,.98f),5);
        Text(S,X+W*.5f,Y,14.5f,Paper,true,true);
    }
    void Icon(float X,float Y,float S,FLinearColor C)const
    {
        auto L=[&](float A,float B,float D,float E){Line(X+A*S,Y+B*S,X+D*S,Y+E*S,C,FMath::Max(1.25f,S*1.5f));};
        const float Border[][2]={{17,40},{20,31},{15,24},{3,20},{0,13},{5,6},{10,5},{13,1},{19,0},{21,8},{24,1},{31,2},{34,6},{40,8},{43,13},{39,20},{27,25},{20,31}};
        for(int32 i=1;i<18;++i)L(Border[i-1][0],Border[i-1][1],Border[i][0],Border[i][1]);
        L(20,30,11,6);L(20,31,3,13);L(20,29,21,8);L(21,30,33,7);L(22,30,40,14);
    }
    void Arrow(float X,float Y,int Side,FLinearColor C,float S=1.f)const
    {
        Line(X-3*Side*S,Y-5*S,X+2*Side*S,Y,C,1.8f);
        Line(X+2*Side*S,Y,X-3*Side*S,Y+5*S,C,1.8f);
    }
};
}

void UQingViewport::PostRender(UCanvas* Canvas)
{
    Super::PostRender(Canvas);
    if(!Canvas || !bStarted || !BoundPawn.IsValid() || Canvas->SizeX<100 || Canvas->SizeY<100)return;
    if(Page==EQingPage::Live && (bDevHide || !Hints || bWaiting))return;
    if(!Face)
    {
        const FString Root=FPaths::EngineContentDir()/TEXT("Slate/Fonts");
        auto Font=[&](const TCHAR* File)
        {
            TSharedPtr<FCompositeFont> Composite=MakeShared<FCompositeFont>(FName(TEXT("Regular")),Root/File,EFontHinting::Default,EFontLoadingPolicy::LazyLoad);
            Composite->FallbackTypeface.Typeface=FTypeface(FName(TEXT("Regular")),Root/TEXT("DroidSansFallback.ttf"),EFontHinting::Default,EFontLoadingPolicy::LazyLoad);
            return Composite;
        };
        Face=Font(TEXT("Roboto-Medium.ttf"));Latin=Font(TEXT("Roboto-Bold.ttf"));
    }
    MapScale=FMath::Min(Canvas->SizeX/1280.f,Canvas->SizeY/720.f);
    Padding=FVector2D((Canvas->SizeX-1280.f*MapScale)*.5,(Canvas->SizeY-720.f*MapScale)*.5);
    FVisitPaint V{Canvas,Face,Latin,Padding,MapScale};
    namespace C=QingCmd;
    Hits.Reset();Order.Reset();
    const bool Live=Page==EQingPage::Live;
    const bool ShowTip=WorldAge<11.0f || Hints==2;
    const bool Toast=!Notice.IsEmpty() && TipAge<2.5f;
    if(Live)
    {
        if(ShowTip)
        {
            V.Alpha=Hints==2?1.f:FMath::Clamp(11.f-WorldAge,0.f,1.f);
            V.Round(29,28,302,71,Tint(0x091d21,.88f),12);
            V.Icon(47,46,.88f,Gold);
            V.Text(TEXT("清水河校区"),100,49,20,Paper);
            V.Text(FString(Tones[Tone])+TEXT("    /    ")+Modes[int32(bFlight)]+TEXT("    /    ")+Speeds[Pace],100,78,15,Sage);
            V.Round(30,591,515,98,Tint(0x091e22,.90f),13);
            V.Key(TEXT("W A S D"),50,620,83);V.Text(TEXT("移动"),145,620,16,Paper);
            V.Key(TEXT("Q / E"),202,620,57);V.Text(TEXT("下降 / 上升"),271,620,16,Paper);
            V.Key(TEXT("鼠标"),388,620,52);V.Text(TEXT("环顾"),452,620,16,Paper);
            V.Key(TEXT("Z"),50,660);V.Text(TEXT("慢行"),97,660,16,Paper);
            V.Key(TEXT("X"),156,660);V.Text(TEXT("巡游"),203,660,16,Paper);
            V.Key(TEXT("C"),263,660);V.Text(TEXT("加速"),310,660,16,Paper);
            V.Key(TEXT("H"),388,660,52);V.Text(TEXT("帮助"),452,660,16,Paper);
            V.Alpha=1.f;
        }
        V.Round(1029,642,221,47,Tint(0x091e22,.84f),11);
        V.Key(TEXT("M"),1044,665,30,25);V.Text(TEXT("导览"),1081,665,15.5f,Paper);
        V.Box(1127,656,1,18,Rule);
        V.Key(TEXT("Esc"),1142,665,42,25);V.Text(TEXT("菜单"),1193,665,15.5f,Gold);
        if(Toast)
        {
            V.Alpha=FMath::Clamp((2.5f-TipAge)*2.f,0.f,1.f);
            V.Round(510,40,260,46,Tint(0x091e22,.86f),21);
            V.Text(Notice,640,63,18,Gold,true);
        }
        return;
    }

    V.Box(-Padding.X/MapScale,-Padding.Y/MapScale,Canvas->SizeX/MapScale,Canvas->SizeY/MapScale,Tint(0x031318,Page==EQingPage::Home?.35f:.64f));
    auto Button=[&](float X,float Y,float W,float H,int32 Action,const FString& Label,bool Primary=false,bool Selected=false,bool Danger=false)
    {
        const bool Hot=Focus==Action;
        const auto Base=Danger?Warn:Gold;
        const auto Fill=Primary? (Hot?Paper:Base) : Selected?(Hot?Paper:Sage): Hot?Soft:Tile;
        V.Round(X,Y,W,H,Fill,8);
        if(Hot && !Primary && !Selected)V.Round(X+3,Y+9,3,H-18,Gold,1.5f);
        V.Text(Label,X+.5f*W,Y+.5f*H,17,Primary||Selected?Ink:(Danger?Warn:Paper),true);
        PushHit(X,Y,W,H,Action);
    };
    auto Back=[&](float X,float Y)
    {
        Button(X,Y,128,42,C::Back,bQuickMap?TEXT("Esc    继续"):TEXT("Esc    返回"));
    };

    if(Page==EQingPage::Home)
    {
        V.Round(60,52,391,616,Night,22);
        V.Icon(95,91,.98f,Gold);
        V.Text(TEXT("UESTC    /    QINGSHUIHE"),155,99,13.8f,Gold,false,true);
        V.Text(TEXT("清水河校园漫游"),155,126,21,Paper);
        V.Box(94,163,323,1,Rule);
        V.Dot(101,196,4,Sage);
        V.Text(TEXT("已暂停"),115,196,16,Sage);
        V.Text(TEXT("ESC"),380,196,14,Muted,false,true);
        const TCHAR* Titles[]={TEXT("继续漫游"),TEXT("校园导览"),TEXT("操作说明"),TEXT("漫游设置"),TEXT("退出游戏")};
        const TCHAR* Keys[]={TEXT("Esc"),TEXT("M"),TEXT("H"),TEXT(""),TEXT("F10")};
        for(int32 i=0;i<5;++i)
        {
            const int32 Action=i+1;const float Y=229+i*65;
            const bool Hot=Action==Focus;
            V.Round(90,Y,331,55,Hot?Gold:Tile,10);
            V.Text(FString::Printf(TEXT("%02d"),Action),111,Y+27,14,Hot?Olive:Muted,false,true);
            V.Text(Titles[i],156,Y+27,20,Hot?Ink:(i==4?Warn:Paper));
            V.Text(Keys[i],347,Y+27,15,Hot?Olive:Muted,true,true);
            V.Arrow(398,Y+27,1,Hot?Ink:Muted);
            PushHit(90,Y,331,55,Action);
        }
        V.Box(94,568,323,1,Rule);
        V.Text(TEXT("方向键选择     Enter 确认     Esc 返回"),95,606,15,Muted);
        V.Text(TEXT("CAMPUS WALK    /    1.4"),95,636,12,Sage,false,true);
        V.Round(790,492,430,176,Night,18);
        V.Text(Nearest,816,525,21,Paper);
        V.Text(TEXT("附近视点"),1115,525,15,Sage);
        V.Text(TEXT("时段"),816,573,16,Muted);
        for(int32 i=0;i<3;++i)Button(880+105*i,554,96,39,C::Scene+i,Tones[i],false,Tone==i);
        V.Text(TEXT("视角"),816,626,16,Muted);
        for(int32 i=0;i<2;++i)Button(880+157*i,606,148,39,C::Mode+i,Modes[i],false,int32(bFlight)==i);
        return;
    }

    if(Page==EQingPage::Exit)
    {
        V.Round(374,208,532,305,Night,22);
        V.Icon(419,246,.95f,Gold);
        V.Text(TEXT("退出校园漫游？"),419,320,29,Paper);
        V.Text(TEXT("漫游窗口将关闭，已修改的设置会保留。"),419,369,17,Muted);
        Button(419,423,210,53,C::Leave,TEXT("返回菜单"));
        Button(645,423,214,53,C::Quit,TEXT("确认退出"),true,false,true);
        return;
    }

    if(Page==EQingPage::Prefs)
    {
        V.Round(195,50,890,620,Night,22);
        V.Text(TEXT("漫游设置"),245,105,31,Paper);
        V.Text(TEXT("PREFERENCES"),398,111,13,Gold,false,true);
        Back(903,83);
        V.Box(245,147,788,1,Rule);
        auto Row=[&](float Y,const TCHAR* Label,int32 Action,int32 Active,std::initializer_list<const TCHAR*> Options)
        {
            V.Text(Label,246,Y,18,Paper);
            const float W=592.f/Options.size();int32 i=0;
            for(const TCHAR* Name:Options)
            {
                Button(449+W*i,Y-21,W-9,42,Action+i,Name,false,Active==i);
                ++i;
            }
        };
        Row(180,TEXT("移动速度"),C::Pace,Pace,{TEXT("慢行"),TEXT("巡游"),TEXT("加速")});
        Row(236,TEXT("画面质量"),C::Quality,Quality,{TEXT("流畅"),TEXT("均衡"),TEXT("高清")});
        Row(292,TEXT("鼠标灵敏度"),C::Look,Gain,{TEXT("0.5x"),TEXT("0.75x"),TEXT("1.0x"),TEXT("1.35x"),TEXT("1.8x")});
        Row(348,TEXT("路人数量"),C::People,Density,{TEXT("关闭"),TEXT("稀疏"),TEXT("常规"),TEXT("热闹")});
        Row(404,TEXT("操作提示"),C::Hint,Hints,{TEXT("隐藏"),TEXT("自动收起"),TEXT("常驻")});
        Row(460,TEXT("垂直视角"),C::Reverse,Invert,{TEXT("正常"),TEXT("反转")});
        Row(516,TEXT("画面亮度"),C::Light,Brightness,{TEXT("偏暗"),TEXT("标准"),TEXT("明亮"),TEXT("更亮")});
        V.Box(245,557,788,1,Rule);
        V.Text(TEXT("上下选项    左右调整    修改后自动保存"),246,610,16,Muted);
        Button(877,588,156,44,C::Reset,TEXT("恢复默认"));
        return;
    }

    if(Page==EQingPage::Keys)
    {
        V.Round(122,54,1036,608,Night,22);
        V.Text(TEXT("操作说明"),170,108,30,Paper);
        V.Text(TEXT("CONTROLS"),320,114,13,Gold,false,true);
        Back(981,86);
        V.Box(170,151,938,1,Rule);
        const TCHAR* Keys[][2]={
            {TEXT("W  A  S  D"),TEXT("向前、向左、向后、向右")},{TEXT("移动鼠标"),TEXT("转动视角与飞行方向")},
            {TEXT("Q  /  E"),TEXT("下降与上升")},{TEXT("Z  /  X  /  C"),TEXT("慢行、巡游、加速")},
            {TEXT("Esc"),TEXT("暂停、修改设置或退出")},{TEXT("M  /  H"),TEXT("校园导览与操作说明")},
            {TEXT("F9  /  F10"),TEXT("截图与退出确认")},{TEXT("Home"),TEXT("返回银杏大道")},
            {TEXT("F6  F7  F8"),TEXT("切换白昼、黄昏、夜晚")},
            {TEXT("V  /  B  /  N"),TEXT("以角色飞行进入三个时段")},
            {TEXT("1  2  3  4"),TEXT("银杏大道、钟楼、主楼、喷泉")},
            {TEXT("5  6  7"),TEXT("中庭、阅览区、校训连廊")},
            {TEXT("8  9  0"),TEXT("时间广场、木屋、鸟瞰")},
            {TEXT("F1  F2  F3"),TEXT("图书馆、品学楼、立人楼")},
            {TEXT("F4  /  F5"),TEXT("学知苑、银桦餐厅")},
            {TEXT("Alt + Enter"),TEXT("切换全屏与窗口")}};
        for(int32 i=0;i<16;++i)
        {
            const float X=171+(i/8)*493,Y=191+50*(i%8);
            V.Key(Keys[i][0],X,Y,130,34);V.Text(Keys[i][1],X+148,Y,17,Paper);
        }
        V.Box(170,582,938,1,Rule);
        V.Text(TEXT("在导览里点击地点预览，按 Enter 前往。室内和特写使用慢速自由视角。"),170,616,16,Sage);
        return;
    }


    if(Page==EQingPage::Guide)
    {
        V.Round(65,32,1150,656,Night,22);
        V.Text(TEXT("校园导览"),106,83,30,Paper);
        V.Text(FString::Printf(TEXT("%02d  /  %02d"),Index+1,Places.Num()),282,88,16,Gold,false,true);
        Back(1049,61);
        V.Text(TEXT("点击地点预览     Enter 前往     左右键翻页"),541,85,16,Muted);
        V.Box(104,120,1073,1,Rule);
        if(Places.Num()==0){V.Text(TEXT("导览数据暂不可用"),112,188,19,Muted);return;}
        for(int32 i=Offset;i<FMath::Min(Offset+7,Places.Num());++i)
        {
            const auto& P=Places[i];
            const float Y=145+(i-Offset)*53;
            const int32 Action=C::Place+i;
            const bool On=Index==i;
            V.Round(105,Y,374,46,On?Gold:Focus==Action?Soft:Tile,8);
            V.Text(FString::Printf(TEXT("%02d"),i+1),120,Y+23,15,On?Olive:Muted,false,true);
            V.Text(P.Title,160,Y+23,18,On?Ink:Paper);
            V.Text(P.Group,326,Y+23,14.4f,On?Olive:Sage);
            V.Text(P.Key,420,Y+23,14.4f,On?Ink:Muted,true,true);
            PushHit(105,Y,374,46,Action);
        }
        Button(105,526,127,41,C::Prev,TEXT("上一页"));
        Button(352,526,127,41,C::Next,TEXT("下一页"));
        V.Text(FString::Printf(TEXT("%d   /   %d"),Offset/7+1,(Places.Num()+6)/7),292,546,17,Muted,true,true);
        const auto& Selected=Places[Index];
        Button(105,593,374,54,C::Jump,FString(TEXT("前往    "))+Selected.Title,true);
        const float Left=503,Top=148,Edge=458;
        V.Round(498,136,679,515,Tint(0x10272a),10);
        if(Plan)V.Canvas->K2_DrawTexture(Plan,V.Pt(Left,Top),FVector2D(Edge,Edge)*MapScale,
            FVector2D::ZeroVector,FVector2D::UnitVector,FLinearColor::White,BLEND_Opaque);
        auto OnPlan=[&](const FVector& Point)
        {
            return FVector2D(Left+Edge*(Point.X*.01+1045.)/2150.,Top+Edge*(1095.+Point.Y*.01)/2150.);
        };
        V.Box(964,158,1,446,Rule);
        V.Text(Tones[Tone],982,178,15,Sage);
        V.Text(TEXT("游戏预览"),1089,178,15,Muted);
        V.Round(980,203,180,103,Soft,5);
        if(Card)
        {
            V.Canvas->K2_DrawTexture(Card,V.Pt(982,205),FVector2D(176,99)*MapScale,
                FVector2D::ZeroVector,FVector2D::UnitVector,FLinearColor::White,BLEND_Opaque);
            PushHit(982,205,176,99,C::Jump,false);
        }
        else V.Text(TEXT("校园漫游"),1070,254,16,Sage,true);
        V.Text(Selected.Title,982,332,18,Paper);
        V.Text(Selected.bQuiet?TEXT("慢速自由视角"):TEXT("户外漫游"),982,362,15,Muted);
        V.Box(982,392,175,1,Rule);
        V.Dot(987,425,4,Sage);V.Text(TEXT("当前位置"),1002,425,15,Muted);
        V.Dot(987,456,4,Gold);V.Text(TEXT("已选择"),1002,456,15,Muted);
        V.Dot(987,487,3,Paper);V.Text(TEXT("其他视点"),1002,487,15,Muted);
        V.Text(TEXT("N"),1132,420,17,Paper,true,true);
        V.Line(1132,449,1132,482,Gold,2);V.Line(1132,444,1124,459,Gold,2);V.Line(1132,444,1140,459,Gold,2);
        V.Box(982,526,175,1,Rule);
        V.Line(984,566,1026.6,566,Paper);V.Line(984,561,984,571,Paper);V.Line(1026.6,561,1026.6,571,Paper);
        V.Text(TEXT("200 m"),1039,566,15,Muted);
        V.Text(TEXT("示意图    /    位置与尺寸为近似值    ·    © OpenStreetMap contributors"),516,629,13,Muted);
        TArray<FVector2D> Marks;
        for(int pass=0;pass<2;++pass)
        {
            for(int32 i=0;i<Places.Num();++i)
            {
                if(i==Index || ((i>=Offset && i<Offset+7)?1:0)!=pass)continue;
                const FVector2D P=OnPlan(Places[i].Position);
                if(Marks.ContainsByPredicate([&](const FVector2D& D){return (D-P).SizeSquared()<49.;}))continue;
                Marks.Add(P);
                V.Dot(P.X,P.Y,5,Ink);
                V.Dot(P.X,P.Y,Hover==C::Pin+i?5:3.2f,Hover==C::Pin+i?Gold:Paper);
                PushHit(P.X-6,P.Y-6,12,12,C::Pin+i,false);
            }
        }
        const FVector2D PP=OnPlan(BoundPawn->GetActorLocation());
        const auto At=OnPlan(Selected.Position);
        if(PP.X>Left && PP.X<Left+Edge && PP.Y>Top && PP.Y<Top+Edge)
        {
            const auto D=GetWorld()->GetFirstPlayerController()->GetControlRotation().Yaw*PI/180.;
            const FVector2D Ahead=PP+FVector2D(FMath::Cos(D),FMath::Sin(D))*16.;
            V.Dot(PP.X,PP.Y,10,Ink);
            V.Line(PP.X,PP.Y,Ahead.X,Ahead.Y,Sage,3.5);
            V.Dot(PP.X,PP.Y,7,Sage);
        }
        V.Dot(At.X,At.Y,13,Tint(0xf4bd5d,.34f));V.Dot(At.X,At.Y,8,Ink);V.Dot(At.X,At.Y,5,Gold);
        const float Width=FMath::Max(102.f,Selected.Title.Len()*17.f+30);
        const float X=FMath::Clamp(float(At.X)-Width*.5f,503.f,956-Width);
        const float Y=At.Y<204?At.Y+17:At.Y-50;
        V.Round(X,Y,Width,32,Gold,7);V.Text(Selected.Title,X+Width*.5f,Y+16,16,Ink,true);
    }
}
