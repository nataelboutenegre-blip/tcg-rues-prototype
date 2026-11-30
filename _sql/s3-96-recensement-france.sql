-- s3-96 (30/11/2026) : le Recensement (Mess) ne tire que des communes françaises.
-- Avec l'Espagne, 44 % des tirages étaient étrangers (25 % espagnols). Décision de Nataël : France seulement.
create or replace function public.mess_rec_commune(p_sauf text[])
 returns jsonb language plpgsql security definer set search_path to 'public'
as $function$
declare
  t jsonb := (mess_cfg() -> 'recensement' -> 'tranches');
  k integer;
  r record;
begin
  k := floor(random() * jsonb_array_length(t))::int;
  select c.code, c.nom, c.departement, c.population into r
    from communes c
   where c.population >= (t -> k ->> 0)::int and c.population < (t -> k ->> 1)::int
     and pays_de(c.departement) = 'FR'   -- 30/11 : France seulement (décision de Nataël, l'Espagne faisait 25 % des tirages)
     and not (c.code = any(coalesce(p_sauf, '{}')))
   order by random() limit 1;
  return jsonb_build_object('code', r.code, 'nom', r.nom, 'dept', r.departement, 'pop', r.population);
end;
$function$;
