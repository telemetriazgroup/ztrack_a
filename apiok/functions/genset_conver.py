

#1F030000,1F030000,FF0,574,2D1,204,D3,FB4,0,0,4,0,0,3,332,1004,205,8B,2D2,60D
texto_ja = "1F030000,1F030000,FF0,574,2D1,204,D3,FB4,0,0,4,0,0,3,332,1004,205,8B,2D2,60D"

def procesar_genset(texto_json):

    pre_proceso = procesar_d00(texto_json)
    pasar_a_objeto = array_datos_genset(pre_proceso)
    return pasar_a_objeto


def swap_endian(hex_str: str) -> int:
    """
    Convierte hex little-endian a entero.
    'DE020000' → 0x000002DE → 734
    """
    # Invertir bytes: agrupar de 2 en 2 y revertir
    bytes_reversed = bytes.fromhex(hex_str)[::-1]
    return int(bytes_reversed.hex(), 16)

# Ejemplo
timer1_raw = "DE020000"
valor = swap_endian(timer1_raw)
print(f"0x{valor:08X} → {valor} horas")


def procesar_d00(text):
    # Dividir el texto en elementos separados por comas
    hex_elements = text.split(',')
    if len(hex_elements)==20 :
        # Convertir cada elemento hexadecimal a decimal
        #los elemntos 1 y 2 son timer  , se deben invertir antes de tomar como hexadeciomal ejemplo vienie timer1 = "DE020000" se debe invertir a "000002DE"
        #por ejemplo si viene: ABCDEFHG  pasa a ser HGEFCDAB
        #"DE020000" pasa a ser "000002DE" no se agrega ceros solo se orden alos elemntos de manera inversa
        hex_elements[0] = swap_endian(hex_elements[0])
        hex_elements[1] = swap_endian(hex_elements[1])
        print(hex_elements)

        #CONVERTIR A TODOS MENOS A LOS ELEMENTOS 0 Y 1 DEL ARRAY EN int(hex_elem, 16) 

        decimal_array = [int(hex_elem, 16) if hex_elem not in [hex_elements[0], hex_elements[1]] else hex_elem for hex_elem in hex_elements]
    else :
        decimal_array=0
    
    return decimal_array



def array_datos_genset(ar):
    if ar==None :
        #llenar array e puros ceros 
        ar=[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
    #establecer un objeto para procesar : 
    genset = {
        "Tr_Timer1":ar[0]/1,
        "Tr_Timer2":ar[1]/1,
        "Rt_Voltage":ar[2]/10,
        "Rt_Battery":ar[3]/100,
        "Rt_Water":ar[4]/10,
        "Rt_Frequency":ar[5]/10,
        "Rt_Fuel":ar[6]/10,
        "Rt_Voltaje2":ar[7]/10,
        "Rt_Rotor":ar[8]/10,
        "Rt_Field":ar[9]/10,
        "Dv_Setting":ar[10]/1,
        "Dv_Alarm":ar[11]/1,
        "Dv_Message":ar[12]/1,
        "Dv_Mode":ar[13]/1,
        "Dv_Fuel":ar[14]/10,
        "Dv_Voltage":ar[15]/10,
        "Dv_Frequency":ar[16]/10,
        "Dv_Battery":ar[17]/10,
        "Dv_Water":ar[18]/10,
        "Dv_rpm":ar[19]/1
    }
    print(genset)
    return  genset
