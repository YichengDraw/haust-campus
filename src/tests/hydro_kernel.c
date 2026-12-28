// Explicit Cartesian Godunov finite volumes. SI units inside the kernel.
// The static workspace is private to a single WebAssembly instance.
#define EXPORT(name) __attribute__((export_name(#name)))
#define N (256 * 256)
#define G 9.81
#define MMPH (1.0 / 3600000.0)
#define EPS 1.e-10
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
enum { BED, MANNING, FILMCAP, PERM, COVER, DRIP, GRATE, ROOF, PIPE,
       H, QX, QY, FILM, SWE, CANOPY, SOIL, RESERVOIR,
       DH, DX, DY, VELX, VELY, CELERITY, NPLANES };
enum { TIME, STEPS, INITIAL, RAIN, SNOW, DOWNPIPE, INFIL, EVAP, DRAIN, OUTSIDE,
       MOBILE, ADHERED, FROZEN, TREES, ROOFS, MINHEIGHT, MAXHEIGHT, MAXSPEED,
       CFL, LIMITS, MELT, RESIDUAL, NVALUES };
static double field[NPLANES][N], sum[NVALUES];
static u16 rgba[N * 4];
static unsigned char lower_air[2*80*72*4];
static float shelter_u[N],shelter_v[N];
static int flow_available;
static double air_rho=.001225;
static int nx, n, exterior;
static double dx, area;
EXPORT(plane) double *plane(int k) { return field[k]; }
EXPORT(pixels) u16 *pixels(void) { return rgba; }
EXPORT(values) double *values(void) { return sum; }
EXPORT(configure) void configure(int cols, int rows, double spacing, int open) {
    nx = cols; n = cols*rows; dx = spacing; area = dx*dx; exterior = open;
}
static inline double mx(double a, double b) { return a > b ? a : b; }
static inline double mn(double a, double b) { return a < b ? a : b; }
static inline double ab(double x) { return __builtin_fabs(x); }
static inline double rt(double x) { return __builtin_sqrt(x); }
EXPORT(flowBuffer) unsigned char *flowBuffer(void){return lower_air;}
// Inlet-normalized velocity at the lowest resolved air layer. Average two
// nearby heights to avoid aliasing at stair edges and the boundary of shrubs.
static inline float component(int a,int c){
    return (.81f*lower_air[a+c]+.19f*lower_air[80*72*4+a+c]-128.f)/46.f;
}
EXPORT(flowDensity) void flowDensity(double rho){air_rho=rho*.001;}
EXPORT(localAir) void localAir(int enabled){
    flow_available=enabled;
    if(!enabled)return;
    for(int i=0;i<n;i++){
        double x=((-64+(i%nx+.5)*dx)+55.)/1.25-.5;
        double y=((-24+(i/nx+.5)*dx)+11.25)/1.25-.5;
        if(x<0||y<0||x>=79||y>=71){shelter_u[i]=123.f;continue;}
        int a=4*((int)x+80*(int)y);
        float r=x-(int)x,s=y-(int)y;
        for(int c=0;c<2;c++){
            float lo=component(a,c)*(1-r)+component(a+4,c)*r;
            float hi=component(a+320,c)*(1-r)+component(a+324,c)*r;
            (c==0?shelter_u:shelter_v)[i]=lo*(1-s)+hi*s;
        }
    }
}
static inline double cubeRoot(double x) {
    // Positive depths only. Two Newton refinements for the friction term.
    union { double d; u64 i; } z = { .d = x };
    z.i = z.i / 3 + 0x2a9f7893aaa00000ULL;
    double a = z.d;
    a = (2*a + x/(a*a))/3;
    return (2*a + x/(a*a))/3;
}
static inline u16 half(float x) {
    union { float f; u32 i; } v = { .f = x };
    if (x < 0x1p-14f) return (u16)(x*0x1p24f + .5f);
    return (u16)((v.i - 0x38000000u + 0x1000u) >> 13);
}
#define P(k,i) field[k][i]
#define ALL for(int i = 0; i < n; ++i)
// School roof liquid runoff comes from weather.outlets. Smaller independent
// roofs are signed positive. Both route their melt towards the indexed eave.
EXPORT(reset) void reset(double rainMm, double snowMm) {
    for (int k = H; k < NPLANES; ++k) ALL P(k,i)=0;
    for (int k = 0; k < NVALUES; ++k) sum[k]=0;
    ALL {
        double rain = rainMm*.001;
        P(SWE,i) = snowMm*.001;
        if (P(ROOF,i)) {
            rain *= P(ROOF,i) > 0;
            P(RESERVOIR,i) = rain;
        } else {
            double intercepted = mn(.00048,rain)*P(COVER,i);
            P(CANOPY,i) = intercepted;
            double liquid = rain-intercepted;
            P(FILM,i) = mn(liquid,P(FILMCAP,i));
            P(H,i) = liquid - P(FILM,i);
        }
        sum[INITIAL] += (rain + P(SWE,i))*area;
    }
}
// Hydrostatic reconstruction (Audusse et al.). Subtract each adjacent
// reconstructed hydrostatic pressure from that cell's normal flux. The
// omitted original pressure terms cancel between opposite faces exactly.
static inline void face(int i, int j, int normal, int tang, int fix, int fiy, double k) {
    double l=P(H,i), r=P(H,j);
    if (l+r < EPS) return;
    double dz=P(BED,j)-P(BED,i);
    double hl=mx(0,l-mx(0,dz)), hr=mx(0,r+mn(0,dz));
    if (hl+hr < EPS) {
        // Dry wall higher than the free surface. Reflect normal momentum.
        if (l>EPS) P(fix,i)-=k*l*P(normal,i)*(P(CELERITY,i)+ab(P(normal,i)));
        if (r>EPS) P(fix,j)-=k*r*P(normal,j)*(P(CELERITY,j)+ab(P(normal,j)));
        return;
    }
    double ul=P(normal,i), ur=P(normal,j), vl=P(tang,i), vr=P(tang,j);
    double cl=hl==l?P(CELERITY,i):rt(G*hl), cr=hr==r?P(CELERITY,j):rt(G*hr);
    double lo=mn(0,hl<EPS?ur-2*cr:mn(ul-cl,ur-cr));
    double hi=mx(0,hr<EPS?ul+2*cl:mx(ul+cl,ur+cr));
    if (hi-lo<EPS) return;
    // HLL flux split into left and right contributions.
    double inv=k/(hi-lo), a=hi*(ul-lo)*hl*inv, b=-lo*(hi-ur)*hr*inv;
    double water=a-b, adv=a*ul-b*ur, side=a*vl-b*vr;
    double dp=.5*G*(hl-hr)*(hl+hr)*inv;
    // Donor cap as a last resort at a retreating wet/dry front.
    double available=water>0?l+P(DH,i):r+P(DH,j);
    if(ab(water)>available) {
        double f=mx(0,available)/ab(water);
        water*=f; adv*=f; side*=f;
        ++sum[LIMITS];
    }
    P(DH,i)-=water; P(DH,j)+=water;
    P(fix,i)-=adv+lo*dp; P(fix,j)+=adv+hi*dp;
    P(fiy,i)-=side; P(fiy,j)+=side;
}
static inline void edge(int i, int sign, int norm, int fix, double k) {
    double h=P(H,i), u=P(norm,i), c=P(CELERITY,i);
    if(h<=EPS) return;
    if (exterior) {
        // Open outer boundary. Flow is allowed to leave, never enter.
        double loss=mn(h+P(DH,i),k*h*mx(0,sign*u+.45*c));
        P(DH,i)-=loss;
        P(DX,i)-=loss*P(VELX,i);
        P(DY,i)-=loss*P(VELY,i);
        sum[OUTSIDE]+=loss*area;
    } else P(fix,i)-=k*h*u*(c+ab(u));
}
// Atmospheric forcing and interception. Liquid transfer, wind shear and
// infiltration share the same time step as the fluxes.
EXPORT(step) double step(double limit, double rain, double snow, double temp, double sun,
                         double evaporation, double wx, double wy) {
    double wave=0, dt=mn(.5,limit);
    // Estimate CFL bound before committing sources. PIPE is m/s per cell.
    ALL {
        double h=P(H,i);
        if(h<EPS && P(PIPE,i)==0) continue;
        double u=h>EPS?mx(ab(P(QX,i)),ab(P(QY,i)))/h:0;
        wave=mx(wave,u+rt(G*(h+dt*(P(PIPE,i)+rain*MMPH))));
    }
    dt=mn(dt,.34*dx/mx(1e-6,wave));
    const double r=rain*MMPH*dt, s=snow*MMPH*dt, e=evaporation*MMPH*dt;
    const double melting=mx(0,temp)*.14*MMPH*dt, sunMelt=mx(0,mn(1,(temp+3)/4))*sun*.8*MMPH*dt;
    const double inlet=rt(wx*wx+wy*wy);
    const double stress=air_rho*.00135*inlet;
    double evap=0, inf=0, drains=0, pipes=0, liquid=0, melted=0;
    // Roof storage drains to adjacent ground first, independent of scan order.
    ALL {
        P(DH,i)=P(DX,i)=P(DY,i)=0;
        double cover=P(COVER,i), roof=P(ROOF,i);
        double ice=P(SWE,i)+s;
        double melt=mn(ice,melting+sunMelt*(1-.75*cover));
        P(SWE,i)=ice-melt;
        melted+=melt;
        if(roof) {
            double input=(roof>0?r:0);
            liquid+=input;
            double stored=P(RESERVOIR,i)+melt+input;
            double out=stored*dt/(7.5+dt);
            P(RESERVOIR,i)=stored-out;
            P(H,(int)ab(roof)-1)+=out;
            continue;
        }
        P(H,i)+=melt;
    }
    double peak=0;
    ALL {
        if(P(ROOF,i)) continue;
        double cover=P(COVER,i), h=P(H,i), u=0, v=0;
        if(h>EPS) { u=P(QX,i)/h; v=P(QY,i)/h; }
        liquid+=r;
        double pipe=P(PIPE,i)*dt;
        pipes+=pipe;
        double rainHere=r, energy=e*(1-.69*cover);
        if(cover>0) {
            double store=P(CANOPY,i)+r*cover;
            double loss=mn(store,e*cover);
            evap+=loss;
            double newStore=mn(.00048*cover,(store-loss)/(1+dt*(.008+.086*P(DRIP,i))));
            rainHere+=P(CANOPY,i)-newStore-loss;
            P(CANOPY,i)=newStore;
        }
        double film=P(FILM,i), cap=P(FILMCAP,i);
        double volume=h+film+rainHere+pipe;
        if(volume<=0) {
            P(SOIL,i)*=1-dt/7200;
            P(H,i)=P(VELX,i)=P(VELY,i)=P(CELERITY,i)=0;
            continue;
        }
        double loss=mn(volume,energy);
        evap+=loss; volume-=loss;
        // Capacity reduces as the top soil wets. Retained infiltration is a
        // sink in this surface budget. SOIL is a dimensionless wetting index.
        double soil=P(SOIL,i);
        double soak=mn(volume,P(PERM,i)*MMPH*dt*(1+2.5*(1-soil)));
        P(SOIL,i)=mn(1.,soil*(1-dt/7200)+soak*125.);
        inf+=soak; volume-=soak;
        film=mn(volume,cap);
        double depth=volume-film;
        P(FILM,i)=film;
        if(P(GRATE,i)>0 && depth>0) {
            double out=mn(depth,P(GRATE,i)*rt(2*G*depth)*dt/area);
            drains+=out; depth-=out;
        }
        P(H,i)=depth;
        if(depth<=EPS) { u=v=0; }
        else if(depth>h) { u*=h/depth; v*=h/depth; }
        P(VELX,i)=u; P(VELY,i)=v;
        P(CELERITY,i)=rt(G*depth);
        peak=mx(peak,mx(ab(u),ab(v))+P(CELERITY,i));
    }
    // Interception, canopy drip and a downpipe can wet a previously dry
    // cell in this source step. Subcycle the transport to its actual speed.
    double left=dt;
    while(left>1.e-12 && peak>0) {
        double sub=mn(left,.34*dx/peak);
        double k=sub/dx;
        sum[CFL]=mx(sum[CFL],peak*k);
        for(int i=0;i<n;++i) {
            if(P(H,i)<EPS && (i==n-1 || P(H,i+1)<EPS) && (i>=n-nx || P(H,i+nx)<EPS)) continue;
            if(i%nx<nx-1) face(i,i+1,VELX,VELY,DX,DY,k);
            else edge(i,1,VELX,DX,k);
            if(i%nx==0) edge(i,-1,VELX,DX,k);
            if(i<n-nx) face(i,i+nx,VELY,VELX,DY,DX,k);
            else edge(i,1,VELY,DY,k);
            if(i<nx) edge(i,-1,VELY,DY,k);
        }
        ALL {
            double h=P(H,i);
            double depth=mx(0,h+P(DH,i));
            P(H,i)=depth;
            if(depth<=EPS) { P(QX,i)=P(QY,i)=0; continue; }
            // Air/water relative velocity sets quadratic tangential stress.
            // Vegetation is already included in the resolved flow coefficients.
            double ux=wx,uy=wy;
            double drag=stress*sub*(1-.81*P(COVER,i));
            if(flow_available && shelter_u[i]<120.f){
                ux=inlet*shelter_u[i]-P(VELX,i);
                uy=inlet*shelter_v[i]-P(VELY,i);
                drag=air_rho*.00135*rt(ux*ux+uy*uy)*sub;
            }
            drag*=depth/(depth+.0015);
            double q=h*P(VELX,i)+P(DX,i)+drag*ux;
            double p=h*P(VELY,i)+P(DY,i)+drag*uy;
            double rough=P(MANNING,i);
            if(rough>0) {
                double d=1+sub*G*rough*rough*rt(q*q+p*p)/(depth*depth*cubeRoot(depth));
                q/=d; p/=d;
            }
            P(QX,i)=q; P(QY,i)=p;
        }
        left-=sub;
        if(left<=1.e-12) break;
        peak=0;
        ALL {
            P(DH,i)=P(DX,i)=P(DY,i)=0.;
            double h=P(H,i);
            double u=h>EPS?P(QX,i)/h:0., v=h>EPS?P(QY,i)/h:0.;
            P(VELX,i)=u;
            P(VELY,i)=v;
            P(CELERITY,i)=rt(G*h);
            peak=mx(peak,mx(ab(u),ab(v))+P(CELERITY,i));
        }
    }
    sum[TIME]+=dt; ++sum[STEPS];
    sum[RAIN]+=liquid*area; sum[SNOW]+=s*n*area; sum[DOWNPIPE]+=pipes*area;
    sum[INFIL]+=inf*area; sum[EVAP]+=evap*area; sum[DRAIN]+=drains*area;
    sum[MELT]+=melted*area;
    return dt;
}
EXPORT(pack) void pack(void) {
    double total=0, films=0, ice=0, trees=0, roofs=0, low=1e10, high=0, top=0;
    ALL {
        double h=P(H,i), q=P(QX,i), p=P(QY,i);
        double speed=h>EPS?rt(q*q+p*p)/h:0;
        double wet=P(FILMCAP,i)>0?P(FILM,i)/P(FILMCAP,i):0;
        if(h>0) wet=1;
        rgba[4*i]=half(h); rgba[4*i+1]=half(wet);
        rgba[4*i+2]=half(P(SWE,i)*8); rgba[4*i+3]=half(speed);
        total+=h; films+=P(FILM,i); ice+=P(SWE,i);
        trees+=P(CANOPY,i); roofs+=P(RESERVOIR,i);
        low=mn(low,h); high=mx(high,h); top=mx(top,speed);
    }
    sum[MOBILE]=total*area; sum[ADHERED]=films*area; sum[FROZEN]=ice*area;
    sum[TREES]=trees*area; sum[ROOFS]=roofs*area;
    sum[MINHEIGHT]=low; sum[MAXHEIGHT]=high; sum[MAXSPEED]=top;
    sum[RESIDUAL]=sum[INITIAL]+sum[RAIN]+sum[SNOW]+sum[DOWNPIPE]
        -sum[INFIL]-sum[EVAP]-sum[DRAIN]-sum[OUTSIDE]-(total+films+ice+trees+roofs)*area;
}
