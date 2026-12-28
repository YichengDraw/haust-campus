"""Pure liquid water near 0.1 MPa. T in °C. Output in SI units."""
def properties(t):
    T=(273.15+t)/300
    # IAPWS SR6-08(2011), section 3, equation 7, table 5
    mu=1e-6*sum(a*T**b for a,b in [(280.68,-1.9),(511.45,-7.7),(61.131,-19.6),(.45903,-40.)])
    # IAPWS R1-76(2014), section 2
    d=1-(273.15+t)/647.096
    sigma=.2358*d**1.256*(1-.625*d)
    # Ambient-pressure density polynomial, atmospheric water
    rho=999.842594+t*(.06793952+t*(-.00909529+t*(.0001001685+t*(-1.120083e-6+t*6.536332e-9))))
    return rho,mu/rho,sigma
