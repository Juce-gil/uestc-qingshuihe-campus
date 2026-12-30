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
    if(Page==EQingPage::Live && (bDevHide || (!Hints && !bPhoto) || bWaiting || bPhotoShot))return;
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
    if(Live && bPhoto)
    {
        if(bGrid)
        {
            const double X0=-Padding.X/MapScale,Y0=-Padding.Y/MapScale;
            const double W=Canvas->SizeX/MapScale,H=Canvas->SizeY/MapScale;
            for(int32 n=1;n<3;++n)
            {
                V.Box(X0+n*W/3,Y0,1.0f/MapScale,H,Tint(0xffffff,.38f));
                V.Box(X0,Y0+n*H/3,W,1.0f/MapScale,Tint(0xffffff,.38f));
            }
        }
        V.Round(34,32,270,54,Tint(0x091d21,.9f),13);
        V.Icon(51,47,.6f,Gold);
        V.Text(TEXT("取景"),93,59,18,Paper);
        V.Text(FString::Printf(TEXT("%.0f°    %.0f mm"),PhotoFov,18.f/FMath::Tan(FMath::DegreesToRadians(PhotoFov*.5f))),162,59,18,Sage,false,true);
        V.Round(168,627,944,58,Tint(0x091d21,.9f),14);
        V.Key(TEXT("滚轮"),189,656,57);V.Text(TEXT("变焦"),259,656,16,Paper);
        V.Key(TEXT("G"),328,656);V.Text(TEXT("构图线"),375,656,16,Paper);
        V.Key(TEXT("R"),455,656);V.Text(TEXT("还原镜头"),502,656,16,Paper);
        V.Key(TEXT("F9"),612,656,46);V.Text(TEXT("保存无界面照片"),672,656,16,Gold);
        V.Key(TEXT("P / Esc"),859,656,80);V.Text(TEXT("退出取景"),953,656,16,Paper);
        if(Toast){V.Round(502,45,276,42,Night,19);V.Text(Notice,640,66,17,Gold,true);}
        return;
    }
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
        V.Round(922,642,328,47,Tint(0x091e22,.84f),11);
        V.Key(TEXT("P"),938,665,30,25);V.Text(TEXT("取景"),977,665,15.5f,Paper);V.Box(1026,656,1,18,Rule);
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
        V.Text(TEXT("CAMPUS WALK    /    1.5"),95,636,12,Sage,false,true);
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
        V.Text(TEXT("导览中按 C 看当前位置，X 看所选视点，F 收藏。P 取景，滚轮变焦，F9 拍照。Backspace 返回上一视点。"),170,616,16,Sage);
        return;
    }


    if(Page==EQingPage::Guide)
    {
        V.Round(49,30,1182,660,Night,20);
        V.Icon(84,62,.87f,Gold);
        V.Text(TEXT("校园导览"),139,79,26,Paper);
        V.Text(FString::Printf(TEXT("%02d 处"),Results.Num()),270,82,15,Sage);
        V.Text(TEXT("Tab 切换分类     ↑ ↓ 选景     ← → 翻页     Enter 前往"),550,81,16,Muted);
        Back(1067,59);
        V.Box(81,117,1115,1,Rule);

        const TCHAR* Filters[]={TEXT("全部"),TEXT("新景"),TEXT("室内"),TEXT("水岸"),TEXT("附近"),TEXT("收藏")};
        for(int32 i=0;i<FilterCount;++i)
        {
            const bool On=Category==i;
            const int32 A=C::Filter+i;
            const float X=80+i*65;
            V.Round(X,141,60,39,On?Sage:(Hover==A?Soft:Tile),8);
            V.Text(Filters[i],X+30,161,16,On?Ink:Paper,true);
            PushHit(X,141,60,39,A,false);
        }
        const FVector Here=BoundPawn->GetActorLocation();
        const bool Valid=Places.IsValidIndex(Index) && Results.Contains(Index);
        for(int32 Rank=Offset;Rank<FMath::Min(Offset+RowsPerPage,Results.Num());++Rank)
        {
            const int32 i=Results[Rank];
            const auto& P=Places[i];
            const float Y=198+(Rank-Offset)*52;
            const int32 Action=C::Place+i;
            const bool On=Index==i;
            V.Round(80,Y,385,45,On?Gold:Hover==Action?Soft:Tile,7);
            V.Text(FString::Printf(TEXT("%02d"),Rank+1),94,Y+22,14,On?Olive:Muted,false,true);
            V.Text(P.Title,131,Y+22,17,On?Ink:Paper);
            if(Stars.Contains(P.Code))V.Dot(314,Y+22,3.5,On?Olive:Gold);
            if(Category==4)
                V.Text(FString::Printf(TEXT("%.0f m"),FVector::Dist(Here,P.Position)*.01),405,Y+22,15,On?Ink:Sage,true,true);
            else
                V.Text(P.Key==TEXT("M · 导览")?(P.bNew?TEXT("1.5"):P.Group==TEXT("新景")?TEXT("地标"):P.Group):P.Key,405,Y+22,14,On?Olive:Muted,true,true);
            PushHit(80,Y,385,45,Action);
        }
        if(Results.IsEmpty())
        {
            V.Round(80,201,385,303,Tile,12);
            V.Icon(252,274,1.05f,Gold);
            V.Text(Category==5?TEXT("还没有收藏的地点"):TEXT("这个分类暂无地点"),273,351,20,Paper,true);
            V.Text(TEXT("选中一个地点，按 F 加入收藏"),273,392,16,Muted,true);
            Button(80,593,385,55,C::Filter,TEXT("查看全部地点"),true);
        }
        else
        {
            Button(80,519,122,41,C::Prev,TEXT("上一页"));
            Button(343,519,122,41,C::Next,TEXT("下一页"));
            V.Text(FString::Printf(TEXT("%d   /   %d"),Offset/RowsPerPage+1,(Results.Num()+RowsPerPage-1)/RowsPerPage),273,540,17,Muted,true,true);
            if(Valid)Button(80,590,385,58,C::Jump,FString(TEXT("前往    "))+Places[Index].Title,true);
        }

        constexpr float Left=491,Top=141,Edge=462;
        V.Round(483,133,478,478,Tint(0x193338),10);
        const double Span=1./(1<<Zoom);
        const FVector2D ViewMin=MapCenter-FVector2D(0.5*Span,0.5*Span);
        const FVector2D ChartMin=V.Pt(Left,Top).RoundToVector();
        const FVector2D ChartMax=V.Pt(Left+Edge,Top+Edge).RoundToVector();
        const FVector2D ChartSize=ChartMax-ChartMin;
        if(Plan)V.Canvas->K2_DrawTexture(Plan,ChartMin,ChartSize,ViewMin,
            FVector2D(Span,Span),FLinearColor::White,BLEND_Opaque);
        if(Zoom>=DetailZoom)
        {
            // Each grid corner maps to one shared device pixel. Clip only after
            // snapping the whole tile so a thin visible strip keeps its UV scale.
            const auto GridCorner=[&](int32 X,int32 Y)
            {
                const FVector2D UV=FVector2D(X,Y)/PlanGridSize;
                return (ChartMin+(UV-ViewMin)*ChartSize/Span).RoundToVector();
            };
            for(const auto& Pair:TileMap)
            {
                if(!Pair.Value)continue;
                const int32 X=Pair.Key%PlanGridSize;
                const int32 Y=Pair.Key/PlanGridSize;
                const FVector2D TileMin=GridCorner(X,Y);
                const FVector2D TileMax=GridCorner(X+1,Y+1);
                const FVector2D DrawMin=FVector2D::Max(ChartMin,TileMin);
                const FVector2D DrawMax=FVector2D::Min(ChartMax,TileMax);
                const FVector2D DrawSize=DrawMax-DrawMin;
                if(DrawSize.GetMin()<=0.)continue;
                const FVector2D TileSize=TileMax-TileMin;
                V.Canvas->K2_DrawTexture(Pair.Value,DrawMin,DrawSize,
                    (DrawMin-TileMin)/TileSize,DrawSize/TileSize,FLinearColor::White,BLEND_Opaque);
            }
        }

        const auto OnChart=[&](const FVector2D& P){
            return P.X>=Left+11 && P.X<Left+Edge-11 && P.Y>=Top+11 && P.Y<Top+Edge-11;
        };
        Clusters.Reset();
        TArray<FVector2D> Centers;
        auto AddPin=[&](int32 i)
        {
            const FVector2D P=ToPlan(Places[i].Position);
            if(!OnChart(P))return;
            int32 Merge=Centers.IndexOfByPredicate([&](const auto& Q){return (Q-P).SizeSquared()<24.*24.;});
            if(Merge<0)
            {
                Merge=Centers.Add(P);
                Clusters.AddDefaulted();
            }
            Clusters[Merge].Add(i);
        };
        if(Valid)AddPin(Index);
        for(int32 i:Results)if(i!=Index)AddPin(i);
        FString Popup;
        FVector2D LabelPt=FVector2D::ZeroVector;
        for(int32 n=Centers.Num()-1;n>=0;--n)
        {
            const auto& Cluster=Clusters[n];
            const auto P=Centers[n];
            const int32 N=Cluster.Num();
            const int32 A=C::Pin+n;
            const bool On=Cluster[0]==Index;
            const bool Hot=Hover==A;
            const float R=N>1?10.f:On?7.f:Hot?6.f:4.1f;
            if(On)V.Dot(P.X,P.Y,R+6,Tint(0xffc664,.36f));
            V.Dot(P.X,P.Y,R+1.8f,Ink);
            V.Dot(P.X,P.Y,R,On?Gold:Hot?Sage:Paper);
            if(N>1)V.Text(FString::FromInt(N),P.X,P.Y,12.5f,Ink,true,true);
            PushHit(P.X-10,P.Y-10,20,20,A,false);
            if(Hot)
            {
                Popup=N>1?FString::Printf(TEXT("%d 处  ·  %s"),N,Zoom<5?TEXT("点击展开"):TEXT("选择视点")):Places[Cluster[0]].Title;
                LabelPt=P;
            }
        }
        const FVector2D PP=ToPlan(Here);
        if(OnChart(PP))
        {
            const auto D=GetWorld()->GetFirstPlayerController()->GetControlRotation().Yaw*PI/180.;
            const FVector2D Delta(FMath::Cos(D),FMath::Sin(D));
            const bool NearPin=Centers.ContainsByPredicate([&](const auto& Pt){return (PP-Pt).SizeSquared()<132.;});
            if(!NearPin){V.Dot(PP.X,PP.Y,8,Ink);V.Dot(PP.X,PP.Y,5.5,Sage);}
            auto Nose=PP+Delta*(NearPin?22.:16.);
            // Keep the observer's arrow within the chart when panning along an edge.
            if(!InPlan(Nose))Nose=PP+Delta*6.;
            const auto Tail=Nose-Delta*8.;
            const FVector2D Wing(-Delta.Y*5.,Delta.X*5.);
            V.Line(Nose.X,Nose.Y,Tail.X+Wing.X,Tail.Y+Wing.Y,Ink,5);
            V.Line(Nose.X,Nose.Y,Tail.X-Wing.X,Tail.Y-Wing.Y,Ink,5);
            V.Line(Nose.X,Nose.Y,Tail.X+Wing.X,Tail.Y+Wing.Y,Sage,3);
            V.Line(Nose.X,Nose.Y,Tail.X-Wing.X,Tail.Y-Wing.Y,Sage,3);
        }
        if(bShowNames)
        {
            struct FLabel { double X,Y;int32 Min;const TCHAR* Title;bool Water=false; };
            static const FLabel Labels[]={
                {-164,-35,0,TEXT("图书馆")},{-303,-471,0,TEXT("主楼")},{252,65,0,TEXT("品学楼")},{208,-164,0,TEXT("立人楼")},
                {-358,53,0,TEXT("西湖"),true},{129,-346,0,TEXT("东湖"),true},{139,502,0,TEXT("学知苑")},
                {119,-755,0,TEXT("体育场")},{-195,-743,1,TEXT("体育馆")},{-259,-64,1,TEXT("电子科技博物馆")},
                {271,-458,1,TEXT("宣邦楼")},{199,-529,1,TEXT("钟楼")},{-52,-120,1,TEXT("时间广场")},
                {44,466,1,TEXT("银桦餐厅")},{569,-5,1,TEXT("综合训练馆")},{-97,-354,1,TEXT("银杏大道")},
                {-112,539,2,TEXT("学生活动中心")},{-311,28,2,TEXT("湖心喷泉"),true},{-375,-28,2,TEXT("木栈桥")},
                {-105,-385,2,TEXT("林间木屋")},{-413,-115,2,TEXT("荷塘"),true},{-380,-40,3,TEXT("天鹅浮舍")},
                {110,26,2,TEXT("银杏大道桥")},{-226,373,2,TEXT("红光右支渠"),true},
                {-127,-398,4,TEXT("银杏大道")},{-161,-445,3,TEXT("银杏大道")},{-70,-318,3,TEXT("银杏大道")}
            };
            TArray<FBox2D> Blocked;
            for(const auto& P:Centers)Blocked.Add(FBox2D(P-FVector2D(13,13),P+FVector2D(13,13)));
            if(OnChart(PP))Blocked.Add(FBox2D(PP-FVector2D(18,18),PP+FVector2D(18,18)));
            TSet<FString> Shown;
            for(const auto& L:Labels)
            {
                if(Zoom<L.Min || Shown.Contains(FString(L.Title)))continue;
                const FVector2D K=ToPlan(FVector(L.X*100.,-L.Y*100.,0.));
                if(!OnChart(K))continue;
                const float W=FCString::Strlen(L.Title)*13.5f+12;
                const FVector2D Half(W*.5,11.);
                for(const int32 OffsetY:{0,-26,26,-40,40})
                {
                    const FVector2D Where=K+FVector2D(0,OffsetY);
                    const FBox2D Candidate(Where-Half,Where+Half);
                    if(!InPlan(Candidate.Min)||!InPlan(Candidate.Max))continue;
                    if(Blocked.ContainsByPredicate([&](const FBox2D& D){return D.Intersect(Candidate);}))continue;
                    Blocked.Add(Candidate);Shown.Add(FString(L.Title));
                    if(OffsetY!=0)
                    {
                        // Lead to a free area on the roof without obscuring a pin.
                        const float Side=OffsetY>0?1.f:-1.f;
                        V.Line(K.X,K.Y+12*Side,K.X,Where.Y-9*Side,Tint(0x123438,.9),1.1);
                    }
                    V.Round(Where.X-W*.5,Where.Y-10,W,20,Tint(0x132c2b,.87f),5);
                    V.Text(L.Title,Where.X,Where.Y,13,L.Water?Sage:Paper,true);
                    break;
                }
            }
        }

        const int32 ActivePin=ExpandedPin==INDEX_NONE?INDEX_NONE:Clusters.IndexOfByPredicate(
            [&](const TArray<int32>& G){return G.Num()>1 && G.Contains(ExpandedPin);});
        if(Clusters.IsValidIndex(ActivePin))
        {
            Popup.Reset();
            const auto& Entries=Clusters[ActivePin];
            const FVector2D P=Centers[ActivePin];
            const float W=205.f,H=34.f*Entries.Num()+40.f;
            const float X=P.X+W+22.f<Left+Edge?P.X+17.f:P.X-W-17.f;
            const float Y=FMath::Clamp(float(P.Y)-H*.5f,Top+3.f,Top+Edge-H-3.f);
            V.Round(X-1,Y-1,W+2,H+2,Rule,10);
            V.Round(X,Y,W,H,Ink,9);
            PushHit(X,Y,W,H,C::ClosePin,false);
            V.Text(TEXT("选择附近视点"),X+12,Y+17,14,Muted);
            V.Text(TEXT("×"),X+W-17,Y+17,20,Paper,true);
            for(int32 n=0;n<Entries.Num();++n)
            {
                const int32 Id=Entries[n],Action=C::Spot+Id;
                const float Y0=Y+33+n*34;
                const bool On=Id==Index;
                V.Round(X+6,Y0,W-12,31,On?Gold:Hover==Action?Soft:Tile,6);
                V.Text(Places[Id].Title,X+16,Y0+15,15,On?Ink:Paper);
                PushHit(X+6,Y0,W-12,31,Action,false);
            }
        }

        if(!Popup.IsEmpty())
        {
            const float W=FMath::Max(108.f,Popup.Len()*16.f+20);
            const float X=FMath::Clamp(float(LabelPt.X)-W*.5f,Left,Left+Edge-W);
            const float Y=LabelPt.Y<Top+47?LabelPt.Y+16:LabelPt.Y-44;
            V.Round(X,Y,W,29,Ink,7);V.Text(Popup,X+W/2,Y+14,15,Gold,true);
        }
        V.Text(Zoom==5?TEXT("滚轮缩放    拖动平移    点击数字选景"):TEXT("滚轮缩放    拖动平移    点击数字展开"),489,635,14,Muted);
        V.Text(TEXT("© OpenStreetMap contributors"),755,635,12.7f,Muted);
        V.Box(973,141,1,506,Rule);
        V.Text(Tones[Tone],990,160,16,Sage);
        V.Text(TEXT("视点预览"),1125,160,15,Muted);
        V.Round(989,190,205,117,Soft,6);
        if(Valid && Card && CardCode.EndsWith(TEXT("/")+Places[Index].Code))
        {
            V.Canvas->K2_DrawTexture(Card,V.Pt(991,192),FVector2D(201,113)*MapScale,
                FVector2D::ZeroVector,FVector2D::UnitVector,FLinearColor::White,BLEND_Opaque);
            PushHit(991,192,201,113,C::Jump,false);
        }
        else V.Icon(1072,231,.88f,Sage);
        if(Valid)
        {
            const auto& Sel=Places[Index];
            const bool Pinned=Stars.Contains(Sel.Code);
            V.Text(Sel.Title,990,337,19,Paper);
            V.Text(FString::Printf(TEXT("%s   ·   %.0f m"),Sel.bQuiet?TEXT("自由视角"):TEXT("户外漫游"),FVector::Dist(Here,Sel.Position)*.01),990,368,15,Muted);
            Button(990,392,203,40,C::Star,Pinned?TEXT("F    取消收藏"):TEXT("F    加入收藏"),false,Pinned);
        }
        V.Box(990,455,202,1,Rule);
        V.Round(990,462,99,32,Hover==C::Here?Soft:Tile,7);
        V.Dot(1000,478,3.5f,Sage);V.Text(TEXT("C  当前位置"),1010,478,13.5f,Paper);
        PushHit(990,462,99,32,C::Here,false);
        if(Valid)
        {
            V.Round(1094,462,99,32,Hover==C::Chosen?Soft:Tile,7);
            V.Dot(1104,478,3.5f,Gold);V.Text(TEXT("X  所选视点"),1114,478,13.5f,Paper);
            PushHit(1094,462,99,32,C::Chosen,false);
        }
        V.Text(TEXT("N"),1172,509,15,Paper,true,true);
        V.Line(1172,520,1165,532,Gold,2);V.Line(1172,520,1179,532,Gold,2);V.Line(1172,520,1172,541,Gold,2);
        const int32 Units[]={200,100,50,25,10,5};
        const float End=993+Units[Zoom]*Edge*(1<<Zoom)/2150.;
        V.Line(993,527,End,527,Paper);V.Line(993,522,993,532,Paper);V.Line(End,522,End,532,Paper);
        V.Text(FString::Printf(TEXT("%d m"),Units[Zoom]),End+12,526,15,Muted);
        V.Text(FString::Printf(TEXT("%dx  示意"),1<<Zoom),990,564,14,Muted);
        V.Round(1083,549,110,31,bShowNames?Soft:Tile,7);
        V.Text(bShowNames?TEXT("L  隐藏地名"):TEXT("L  显示地名"),1138,564,14,bShowNames?Sage:Muted,true);
        PushHit(1083,549,110,31,C::Names,false);
        Button(990,601,49,43,C::ZoomOut,TEXT("−"));
        Button(1045,601,49,43,C::ZoomIn,TEXT("+"));
        Button(1100,601,93,43,C::Recenter,TEXT("R  全图"));
    }
}
